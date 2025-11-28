#!/usr/bin/env python3
import subprocess
import sys
import os
import time
import signal
from pathlib import Path

def run_command(cmd, name):
    print(f"Starting {name}...")
    return subprocess.Popen(cmd, shell=True)

def main():
    processes = []
    
    try:
        # Initialize database
        print("Initializing database...")
        subprocess.run([sys.executable, "database/init_db.py"], check=True)
        time.sleep(1)
        
        # Start backend server
        backend_proc = run_command(f"{sys.executable} backend/server.py", "Backend Server")
        processes.append(backend_proc)
        time.sleep(2)
        
        # Start frontend server (simple HTTP server)
        frontend_proc = run_command(f"{sys.executable} -m http.server 8080 --directory frontend", "Frontend Server")
        processes.append(frontend_proc)
        
        print("\n" + "="*60)
        print("EV CHARGING SCADA SYSTEM STARTED")
        print("="*60)
        print(f"Backend API: http://localhost:5000")
        print(f"WebSocket: ws://localhost:5000/ws")
        print(f"Frontend Dashboard: http://localhost:8080")
        print("="*60)
        print("\nPress Ctrl+C to stop all services\n")
        
        # Keep running
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\nShutting down services...")
        for proc in processes:
            proc.terminate()
        time.sleep(1)
        for proc in processes:
            proc.kill()
        print("All services stopped.")
        sys.exit(0)

if __name__ == "__main__":
    main()