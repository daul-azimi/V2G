import sqlite3
import json
from datetime import datetime, timedelta
import random

def init_database():
    conn = sqlite3.connect('database/ev_fleet.db')
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS ev_vehicles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_id TEXT UNIQUE NOT NULL,
        battery_capacity REAL NOT NULL,
        current_soc REAL NOT NULL,
        target_soc REAL,
        departure_time TEXT,
        arrival_time TEXT,
        charger_id INTEGER,
        status TEXT,
        created_at TEXT
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chargers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        charger_id TEXT UNIQUE NOT NULL,
        location TEXT,
        max_power REAL NOT NULL,
        current_power REAL DEFAULT 0,
        status TEXT DEFAULT 'available',
        ocpp_connected INTEGER DEFAULT 0,
        grid_position_x REAL,
        grid_position_y REAL
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS charging_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT UNIQUE NOT NULL,
        vehicle_id TEXT NOT NULL,
        charger_id TEXT NOT NULL,
        start_time TEXT,
        end_time TEXT,
        start_soc REAL,
        end_soc REAL,
        energy_delivered REAL DEFAULT 0,
        energy_v2g REAL DEFAULT 0,
        status TEXT,
        FOREIGN KEY (vehicle_id) REFERENCES ev_vehicles(vehicle_id),
        FOREIGN KEY (charger_id) REFERENCES chargers(charger_id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS power_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        charger_id TEXT NOT NULL,
        power REAL NOT NULL,
        mode TEXT,
        FOREIGN KEY (charger_id) REFERENCES chargers(charger_id)
    )
    ''')
    
    # Insert sample chargers
    chargers_data = [
        ('CHG-001', 'Zone A - Building 1', 50.0, 0, 'available', 1, 0.0, 0.0),
        ('CHG-002', 'Zone A - Building 2', 50.0, 0, 'available', 1, 1.0, 0.0),
        ('CHG-003', 'Zone B - Parking Lot', 50.0, 0, 'available', 1, 0.5, 1.0)
    ]
    
    cursor.executemany('''
    INSERT OR REPLACE INTO chargers (charger_id, location, max_power, current_power, status, ocpp_connected, grid_position_x, grid_position_y)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', chargers_data)
    
        # Insert sample EVs - Fresh start dengan SoC rendah
    now = datetime.now()
    evs_data = [
        # vehicle_id, battery_capacity, current_soc, target_soc, departure_time, arrival_time, charger_id, status
        ('EV-001', 75.0, 35.0, 80.0, (now + timedelta(hours=5)).isoformat(), now.isoformat(), 1, 'charging', now.isoformat()),
        ('EV-002', 60.0, 25.0, 100.0, (now + timedelta(hours=3)).isoformat(), now.isoformat(), 2, 'charging', now.isoformat()),
        ('EV-003', 80.0, 65.0, 85.0, (now + timedelta(hours=8)).isoformat(), now.isoformat(), 3, 'charging', now.isoformat())
    ]
    
    cursor.executemany('''
    INSERT OR REPLACE INTO ev_vehicles (vehicle_id, battery_capacity, current_soc, target_soc, departure_time, arrival_time, charger_id, status, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', [(ev[0], ev[1], ev[2], ev[3], ev[4], ev[5], ev[6], ev[7], now.isoformat()) for ev in evs_data])
    
    # Insert sample charging sessions
    sessions_data = [
        ('SESS-001', 'EV-001', 'CHG-001', now.isoformat(), None, 45.0, None, 0, 0, 'active'),
        ('SESS-002', 'EV-002', 'CHG-002', now.isoformat(), None, 65.0, None, 0, 0, 'active'),
        ('SESS-003', 'EV-003', 'CHG-003', now.isoformat(), None, 55.0, None, 0, 0, 'active')
    ]
    
    cursor.executemany('''
    INSERT OR REPLACE INTO charging_sessions (session_id, vehicle_id, charger_id, start_time, end_time, start_soc, end_soc, energy_delivered, energy_v2g, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', sessions_data)
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

if __name__ == "__main__":
    init_database()