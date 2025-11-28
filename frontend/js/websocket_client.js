let socket;
let isConnected = false;

function initWebSocket() {
    socket = io('http://localhost:5000');
    
    socket.on('connect', () => {
        console.log('WebSocket connected');
        isConnected = true;
        updateSystemStatus('Connected', 'connected');
        addAlarm('info', 'WebSocket connection established');
    });
    
    socket.on('disconnect', () => {
        console.log('WebSocket disconnected');
        isConnected = false;
        updateSystemStatus('Disconnected', 'disconnected');
    });
    
    socket.on('system_status', (data) => { updateSystemMetrics(data); });
    socket.on('charger_update', (data) => { updateChargerDisplay(data.chargers, data.evs); updateEVTable(data.evs); });
    socket.on('ai_metrics', (data) => { updateAIMetrics(data); });
}

function updateSystemStatus(text, status) {
    const statusDot = document.getElementById('systemStatus');
    const statusText = document.getElementById('statusText');
    if (statusText) statusText.textContent = text;
    if (statusDot) statusDot.style.background = status === 'connected' ? '#4caf50' : '#f44336';
}

function updateSystemMetrics(data) {
    if (data.total_power !== undefined) {
        const totalPowerEl = document.getElementById('totalPower');
        if (totalPowerEl) totalPowerEl.textContent = (data.total_power / 1000).toFixed(2) + ' kW';
    }
}

function addAlarm(type, message) {
    const alarmsList = document.getElementById('alarmsList');
    if (!alarmsList) return;
    const timeStr = new Date().toLocaleTimeString();
    const alarmItem = document.createElement('div');
    alarmItem.className = `alarm-item ${type}`;
    alarmItem.innerHTML = `<span class="alarm-time">[${timeStr}]</span><span class="alarm-text">${message}</span>`;
    alarmsList.insertBefore(alarmItem, alarmsList.firstChild);
    while (alarmsList.children.length > 20) alarmsList.removeChild(alarmsList.lastChild);
}

document.addEventListener('DOMContentLoaded', () => { initWebSocket(); });