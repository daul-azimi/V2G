from flask import Flask, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO
import json
import sys
import os
import threading
import time
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import DatabaseManager
from ai_optimizer.aggregator import HierarchicalAggregator
from backend.ocpp_simulator import OCPP201Simulator
from backend.iso15118_simulator import ISO15118Simulator
from backend.esp32_controller import ESP32Controller
from backend.websocket_handler import WebSocketHandler

with open('config.json', 'r') as f:
    config = json.load(f)

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

db_manager = DatabaseManager(config['database']['path'])
aggregator = HierarchicalAggregator(config)
ocpp_sim = OCPP201Simulator()
iso15118_sim = ISO15118Simulator()
esp32 = ESP32Controller(port=config['esp32']['port'], baudrate=config['esp32']['baudrate'], enabled=config['esp32']['enabled'])
ws_handler = WebSocketHandler(socketio)

system_running = False
optimization_thread = None

@app.route('/api/status', methods=['GET'])
def get_status():
    chargers = db_manager.get_all_chargers()
    evs = db_manager.get_all_evs()
    return jsonify({'status': 'running' if system_running else 'stopped', 'timestamp': datetime.now().isoformat(),
                   'chargers': chargers, 'evs': evs, 'esp32': esp32.get_status()})

@app.route('/api/chargers', methods=['GET'])
def get_chargers():
    return jsonify({'chargers': db_manager.get_all_chargers()})

@app.route('/api/evs', methods=['GET'])
def get_evs():
    return jsonify({'evs': db_manager.get_all_evs()})

@app.route('/api/ai_metrics', methods=['GET'])
def get_ai_metrics():
    return jsonify({'metrics': aggregator.get_optimization_status()})

@app.route('/api/ocpp_messages', methods=['GET'])
def get_ocpp_messages():
    return jsonify({'messages': ocpp_sim.get_recent_messages(50)})

@app.route('/api/iso15118_messages', methods=['GET'])
def get_iso15118_messages():
    return jsonify({'messages': iso15118_sim.get_message_log(50)})

def optimization_loop():
    global system_running
    print("Optimization loop started")
    
    chargers = db_manager.get_all_chargers()
    for charger in chargers:
        ocpp_sim.handle_boot_notification(charger['charger_id'], {"chargingStation": {"vendorName": "SCADA Simulator"}})
    
    evs = db_manager.get_all_evs()
    iso_sessions = {}
    for ev in evs:
        if ev['status'] in ['charging', 'v2g']:
            charger = next((c for c in chargers if c['id'] == ev['charger_id']), None)
            if charger:
                session_id = iso15118_sim.create_session(ev['vehicle_id'], charger['charger_id'])
                iso_sessions[ev['vehicle_id']] = session_id
                iso15118_sim.handle_service_discovery(session_id)
                iso15118_sim.handle_payment_service_selection(session_id, [1, 2])
                # Generate additional ISO messages for demo
                iso15118_sim.handle_charging_status(session_id)
    
    iteration = 0
    while system_running:
        try:
            iteration += 1
            chargers = db_manager.get_all_chargers()
            evs = db_manager.get_all_evs()
            
            power_setpoints = aggregator.optimize_charging(chargers, evs, training=True)
            setpoints_dict = aggregator.generate_setpoints_dict(chargers, power_setpoints)
            
            for i, charger in enumerate(chargers):
                charger_id = charger['charger_id']
                setpoint = setpoints_dict[charger_id]
                power = setpoint['power']
                mode = setpoint['mode']
                
                db_manager.update_charger_power(charger_id, power, mode)
                db_manager.add_power_history(charger_id, power, mode)
                ocpp_sim.send_set_charging_profile(charger_id, power, mode)
                
                ev = next((e for e in evs if e['charger_id'] == charger['id']), None)
                if ev and ev['vehicle_id'] in iso_sessions:
                    session_id = iso_sessions[ev['vehicle_id']]
                    iso15118_sim.simulate_charging_loop(session_id, abs(power))
                
                esp32.update_charger_status(i, power, mode)
                
                if ev:
                    current_soc = ev['current_soc']
                    battery_capacity = ev['battery_capacity']
                    energy_change = (power * 5 / 3600) / battery_capacity * 100
                    new_soc = max(0, min(100, current_soc + energy_change))
                    db_manager.update_ev_soc(ev['vehicle_id'], new_soc)
            
            ws_handler.broadcast_system_status({'iteration': iteration, 'timestamp': datetime.now().isoformat(),
                                               'total_power': sum([abs(s['power']) for s in setpoints_dict.values()])})
            ws_handler.broadcast_charger_update({'chargers': db_manager.get_all_chargers(), 'evs': db_manager.get_all_evs()})
            ws_handler.broadcast_ai_metrics(aggregator.get_optimization_status())
            
            time.sleep(config['aggregator']['update_interval'])
        except Exception as e:
            print(f"Error in optimization loop: {e}")
            time.sleep(5)
    
    print("Optimization loop stopped")

if __name__ == '__main__':
    print("Starting EV Charging SCADA Backend Server...")
    system_running = True
    optimization_thread = threading.Thread(target=optimization_loop, daemon=True)
    optimization_thread.start()
    socketio.run(app, host=config['server']['host'], port=config['server']['port'], debug=config['server']['debug'])