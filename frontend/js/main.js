const API_BASE = 'http://localhost:5000/api';
let currentProtocolTab = 'ocpp';
let updateInterval;

document.addEventListener('DOMContentLoaded', () => {
    console.log('EV Charging SCADA Dashboard initialized');
    startPeriodicUpdates();
    updateTimestamp();
    setInterval(updateTimestamp, 1000);
});

function updateTimestamp() {
    const timestampEl = document.getElementById('timestamp');
    if (timestampEl) timestampEl.textContent = new Date().toLocaleString();
}

function startPeriodicUpdates() {
    fetchSystemStatus();
    updateInterval = setInterval(() => { fetchSystemStatus(); }, 2000);
}

async function fetchSystemStatus() {
    try {
        const response = await fetch(`${API_BASE}/status`);
        const data = await response.json();
        if (data.chargers && data.evs) {
            updateChargerDisplay(data.chargers, data.evs);
            updateEVTable(data.evs);
            updatePowerChart(data.chargers);
            updateSoCChart(data.evs);
            updatePowerSummary(data.chargers);
        }
        if (data.esp32) updateESP32Display(data.esp32);
        fetchAIMetrics();
        if (currentProtocolTab === 'ocpp') fetchOCPPMessages();
        else fetchISO15118Messages();
    } catch (error) {
        console.error('Error fetching system status:', error);
    }
}

function updateChargerDisplay(chargers, evs) {
    const chargerCards = document.getElementById('chargerCards');
    if (!chargerCards) return;
    chargerCards.innerHTML = '';
    chargers.forEach((charger, index) => {
        const ev = evs.find(e => e.charger_id === charger.id);
        const power = charger.current_power / 1000;
        const mode = charger.status || 'idle';
        let modeClass = 'mode-idle', modeText = 'Idle';
        if (power > 0) { modeClass = 'mode-charging'; modeText = 'Charging'; }
        else if (power < 0) { modeClass = 'mode-v2g'; modeText = 'V2G'; }
        const card = document.createElement('div');
        card.className = 'charger-card';
        card.innerHTML = `
            <h3>${charger.charger_id}</h3>
            <div class="charger-info">
                <div class="charger-info-item"><span>Location:</span><span>${charger.location}</span></div>
                <div class="charger-info-item"><span>Power:</span><span>${Math.abs(power).toFixed(2)} kW</span></div>
                <div class="charger-info-item"><span>Max Power:</span><span>${charger.max_power} kW</span></div>
                <div class="charger-info-item"><span>OCPP:</span><span>${charger.ocpp_connected ? '✓ Connected' : '✗ Disconnected'}</span></div>
            </div>
            ${ev ? `<div class="charger-info" style="margin-top:10px;border-top:1px solid rgba(255,255,255,0.3);padding-top:10px;">
                <div class="charger-info-item"><span>Vehicle:</span><span>${ev.vehicle_id}</span></div>
                <div class="charger-info-item"><span>SoC:</span><span>${ev.current_soc.toFixed(1)}%</span></div>
            </div>` : ''}
            <div class="charger-mode ${modeClass}">${modeText}</div>
        `;
        chargerCards.appendChild(card);
    });
}

function updateESP32Display(esp32Status) {
    const ledStates = esp32Status.led_states || [0, 0, 0];
    ledStates.forEach((state, index) => {
        const led = document.getElementById(`led${index}`);
        if (led) {
            led.className = 'led';
            if (state === 0) led.classList.add('off');
            else if (state === 1) led.classList.add('charging');
            else if (state === 2) led.classList.add('v2g');
            else if (state === 3) led.classList.add('error');
        }
    });
    const esp32Info = document.getElementById('esp32Info');
    if (esp32Info) {
        const statusText = esp32Status.enabled ? 
            (esp32Status.connected ? `✓ Connected (${esp32Status.port})` : `✗ Disconnected (${esp32Status.port})`) : '⚠ Simulation Mode';
        esp32Info.innerHTML = `<strong>Status:</strong> ${statusText}<br><strong>Mode:</strong> ${esp32Status.enabled ? 'Hardware' : 'Simulated'}`;
    }
}

function updateEVTable(evs) {
    const tbody = document.getElementById('evTableBody');
    if (!tbody) return;
    tbody.innerHTML = '';
    evs.forEach(ev => {
        const row = document.createElement('tr');
        const departureTime = new Date(ev.departure_time);
        const departureStr = departureTime.toLocaleTimeString();
        let statusClass = 'status-idle', statusText = ev.status || 'idle';
        if (ev.status === 'charging') { statusClass = 'status-charging'; statusText = 'Charging'; }
        else if (ev.status === 'v2g') { statusClass = 'status-v2g'; statusText = 'V2G'; }
        row.innerHTML = `
            <td>${ev.vehicle_id}</td><td>${ev.current_soc.toFixed(1)}%</td><td>${ev.target_soc}%</td>
            <td>${departureStr}</td><td><span class="ev-status ${statusClass}">${statusText}</span></td>
        `;
        tbody.appendChild(row);
    });
}

async function fetchAIMetrics() {
    try {
        const response = await fetch(`${API_BASE}/ai_metrics`);
        const data = await response.json();
        if (data.metrics) updateAIMetrics(data.metrics);
    } catch (error) { console.error('Error fetching AI metrics:', error); }
}

function updateAIMetrics(metrics) {
    document.getElementById('avgReward').textContent = metrics.avg_reward.toFixed(3);
    document.getElementById('totalEpisodes').textContent = metrics.total_episodes;
    document.getElementById('bufferSize').textContent = metrics.replay_buffer_size;
}

async function fetchOCPPMessages() {
    try {
        const response = await fetch(`${API_BASE}/ocpp_messages`);
        const data = await response.json();
        if (data.messages && currentProtocolTab === 'ocpp') updateProtocolMessages(data.messages);
    } catch (error) { console.error('Error fetching OCPP messages:', error); }
}

async function fetchISO15118Messages() {
    try {
        const response = await fetch(`${API_BASE}/iso15118_messages`);
        const data = await response.json();
        if (data.messages && currentProtocolTab === 'iso15118') updateProtocolMessages(data.messages);
    } catch (error) { console.error('Error fetching ISO 15118 messages:', error); }
}

function updateProtocolMessages(messages) {
    const messageList = document.getElementById('messageList');
    if (!messageList) return;
    messageList.innerHTML = '';
    
    if (!messages || messages.length === 0) {
        messageList.innerHTML = '<div class="message-item" style="color:#999;">No messages yet...</div>';
        return;
    }
    
    const recentMessages = messages.slice(-10).reverse();
    recentMessages.forEach(msg => {
        const messageItem = document.createElement('div');
        messageItem.className = 'message-item';
        
        let timeStr = '';
        if (msg.timestamp) {
            const time = new Date(msg.timestamp);
            timeStr = time.toLocaleTimeString();
        }
        
        // Handle different message formats
        let action = '';
        let extraInfo = '';
        
        if (currentProtocolTab === 'ocpp') {
            // OCPP messages
            action = msg.action || 'Unknown';
            let direction = msg.direction || '';
            extraInfo = direction ? `<span style="color:#666;"> (${direction})</span>` : '';
            if (msg.charger_id) {
                extraInfo += `<div style="font-size:0.8em;color:#666;margin-top:3px;">Charger: ${msg.charger_id}</div>`;
            }
        } else {
            // ISO 15118 messages
            action = msg.message_type || 'Unknown';
            if (msg.session_id) {
                extraInfo += `<div style="font-size:0.8em;color:#666;margin-top:3px;">Session: ${msg.session_id.substring(0, 8)}...</div>`;
            }
            if (msg.payload) {
                let payloadInfo = '';
                if (msg.payload.ev_id) {
                    payloadInfo += `EV: ${msg.payload.ev_id} `;
                }
                if (msg.payload.charger_id) {
                    payloadInfo += `Charger: ${msg.payload.charger_id}`;
                }
                if (msg.payload.services) {
                    payloadInfo += `Services: ${Object.keys(msg.payload.services).length}`;
                }
                if (msg.payload.response_code) {
                    payloadInfo += `Status: ${msg.payload.response_code}`;
                }
                if (payloadInfo) {
                    extraInfo += `<div style="font-size:0.8em;color:#666;margin-top:3px;">${payloadInfo}</div>`;
                }
            }
        }
        
        messageItem.innerHTML = `
            <span class="message-time">${timeStr}</span>
            <span class="message-action">${action}</span>
            ${extraInfo}
        `;
        messageList.appendChild(messageItem);
    });
}

function switchTab(tab) {
    currentProtocolTab = tab;
    const buttons = document.querySelectorAll('.tab-btn');
    buttons.forEach(btn => {
        btn.classList.remove('active');
        if (btn.textContent.toLowerCase().includes(tab)) btn.classList.add('active');
    });
    if (tab === 'ocpp') fetchOCPPMessages();
    else fetchISO15118Messages();
}