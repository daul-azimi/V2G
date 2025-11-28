from flask_socketio import emit

class WebSocketHandler:
    def __init__(self, socketio):
        self.socketio = socketio
        self.connected_clients = set()
        self.register_handlers()
    
    def register_handlers(self):
        @self.socketio.on('connect')
        def handle_connect():
            print("Client connected")
            emit('connection_response', {'status': 'connected'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            print("Client disconnected")
    
    def broadcast_system_status(self, data):
        self.socketio.emit('system_status', data)
    
    def broadcast_charger_update(self, charger_data):
        self.socketio.emit('charger_update', charger_data)
    
    def broadcast_ai_metrics(self, metrics):
        self.socketio.emit('ai_metrics', metrics)