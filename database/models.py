import sqlite3
import json
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path='database/ev_fleet.db'):
        self.db_path = db_path
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def get_all_chargers(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM chargers')
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_all_evs(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM ev_vehicles')
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_active_sessions(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM charging_sessions WHERE status = 'active'")
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def update_charger_power(self, charger_id, power, status='charging'):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        UPDATE chargers SET current_power = ?, status = ? WHERE charger_id = ?
        ''', (power, status, charger_id))
        conn.commit()
        conn.close()
    
    def update_ev_soc(self, vehicle_id, soc):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        UPDATE ev_vehicles SET current_soc = ? WHERE vehicle_id = ?
        ''', (soc, vehicle_id))
        conn.commit()
        conn.close()
    
    def add_power_history(self, charger_id, power, mode):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO power_history (timestamp, charger_id, power, mode)
        VALUES (?, ?, ?, ?)
        ''', (datetime.now().isoformat(), charger_id, power, mode))
        conn.commit()
        conn.close()
    
    def get_power_history(self, charger_id=None, limit=100):
        conn = self.get_connection()
        cursor = conn.cursor()
        if charger_id:
            cursor.execute('''
            SELECT * FROM power_history WHERE charger_id = ? ORDER BY timestamp DESC LIMIT ?
            ''', (charger_id, limit))
        else:
            cursor.execute('SELECT * FROM power_history ORDER BY timestamp DESC LIMIT ?', (limit,))
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return results