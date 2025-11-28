import json
from datetime import datetime
import uuid

class ISO15118Simulator:
    def __init__(self):
        self.active_sessions = {}
        self.message_log = []
    
    def create_session(self, ev_id, charger_id):
        session_id = str(uuid.uuid4())
        self.active_sessions[session_id] = {
            "ev_id": ev_id, "charger_id": charger_id, "state": "SessionSetup",
            "created_at": datetime.now().isoformat(), "v2g_enabled": False, "power_delivery_enabled": False
        }
        self.message_log.append({
            "message_type": "SessionSetupReq", "session_id": session_id,
            "payload": {"ev_id": ev_id, "charger_id": charger_id}, "timestamp": datetime.now().isoformat()
        })
        return session_id
    
    def handle_service_discovery(self, session_id):
        if session_id not in self.active_sessions:
            return None
        session = self.active_sessions[session_id]
        session["state"] = "ServiceDiscovery"
        services = {
            "charging": {"service_id": 1, "service_name": "AC_Charging"},
            "v2g": {"service_id": 2, "service_name": "V2G_Bidirectional"}
        }
        self.message_log.append({
            "message_type": "ServiceDiscoveryRes", "session_id": session_id,
            "payload": {"services": services}, "timestamp": datetime.now().isoformat()
        })
        return services
    
    def handle_payment_service_selection(self, session_id, selected_services):
        if session_id not in self.active_sessions:
            return None
        session = self.active_sessions[session_id]
        session["state"] = "PaymentServiceSelection"
        if 2 in selected_services:
            session["v2g_enabled"] = True
        return {"response_code": "OK"}
    
    def simulate_charging_loop(self, session_id, target_power):
        if session_id not in self.active_sessions:
            return None
        target_current = target_power / 400
        evse_present = {"EVSEPresentCurrent": target_current, "EVSEPresentVoltage": 400, "EVSEMaxCurrent": 80}
        return evse_present
    
    def get_message_log(self, limit=50):
        return self.message_log[-limit:]