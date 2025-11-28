import serial
import json

class ESP32Controller:
    def __init__(self, port='COM17', baudrate=115200, enabled=False):
        self.port = port
        self.baudrate = baudrate
        self.enabled = enabled
        self.serial_conn = None
        self.connected = False
        self.led_states = [0, 0, 0]
        if self.enabled:
            self.connect()
    
    def connect(self):
        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
            self.connected = True
            print(f"ESP32 connected on {self.port}")
        except Exception as e:
            print(f"Failed to connect to ESP32: {e}")
            self.connected = False
    
    def send_command(self, command):
        if not self.connected or not self.serial_conn:
            return False
        try:
            cmd_json = json.dumps(command) + '\n'
            self.serial_conn.write(cmd_json.encode())
            return True
        except Exception as e:
            print(f"Error sending command: {e}")
            return False
    
    def set_led(self, led_id, state):
        if led_id < 0 or led_id > 2:
            return False
        self.led_states[led_id] = state
        command = {"type": "set_led", "led_id": led_id, "state": state}
        return self.send_command(command)
    
    def update_charger_status(self, charger_id, power, mode):
        state_map = {'idle': 0, 'charging': 1, 'v2g': 2, 'error': 3}
        state = state_map.get(mode, 0)
        self.set_led(charger_id, state)
        command = {"type": "charger_status", "charger_id": charger_id, "power": round(power, 2), "mode": mode}
        return self.send_command(command)
    
    def get_status(self):
        return {"connected": self.connected, "enabled": self.enabled, "port": self.port, "led_states": self.led_states}
    
    def simulate_mode(self, charger_states):
        if self.enabled:
            return
        for i, state in enumerate(charger_states):
            power = state.get('power', 0)
            if power > 0:
                self.led_states[i] = 1
            elif power < 0:
                self.led_states[i] = 2
            else:
                self.led_states[i] = 0