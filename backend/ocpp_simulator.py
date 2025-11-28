import json
from datetime import datetime
import uuid

class OCPP201Message:
    def __init__(self, message_type, message_id, action, payload):
        self.message_type = message_type
        self.message_id = message_id
        self.action = action
        self.payload = payload
    
    def to_json(self):
        return json.dumps([self.message_type, self.message_id, self.action, self.payload])

class OCPP201Simulator:
    def __init__(self):
        self.connected_chargers = {}
        self.message_queue = []
    
    def handle_boot_notification(self, charger_id, payload):
        response = {"currentTime": datetime.now().isoformat(), "interval": 300, "status": "Accepted"}
        self.connected_chargers[charger_id] = {
            "status": "Available", "last_heartbeat": datetime.now(),
            "vendor": payload.get("chargingStation", {}).get("vendorName", "Unknown")
        }
        return response
    
    def send_set_charging_profile(self, charger_id, power_setpoint, mode='charging'):
        message_id = str(uuid.uuid4())
        charging_schedule = {
            "id": 1, "chargingRateUnit": "W",
            "chargingSchedulePeriod": [{"startPeriod": 0, "limit": abs(power_setpoint), "numberPhases": 3}]
        }
        payload = {
            "evseId": 1,
            "chargingProfile": {
                "id": 1, "stackLevel": 1, "chargingProfilePurpose": "TxProfile",
                "chargingProfileKind": "Absolute", "chargingSchedule": [charging_schedule]
            }
        }
        message = OCPP201Message(2, message_id, "SetChargingProfile", payload)
        self.message_queue.append({
            "charger_id": charger_id, "message": message.to_json(),
            "timestamp": datetime.now().isoformat(), "direction": "to_charger", "action": "SetChargingProfile"
        })
        return message_id
    
    def get_recent_messages(self, limit=50):
        return self.message_queue[-limit:]