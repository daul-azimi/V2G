let powerChart, socChart;
let powerChartData = {
    labels: [],
    datasets: [
        { label: 'Charger 1', data: [], borderColor: 'rgb(75, 192, 192)', backgroundColor: 'rgba(75, 192, 192, 0.2)', tension: 0.4 },
        { label: 'Charger 2', data: [], borderColor: 'rgb(255, 99, 132)', backgroundColor: 'rgba(255, 99, 132, 0.2)', tension: 0.4 },
        { label: 'Charger 3', data: [], borderColor: 'rgb(54, 162, 235)', backgroundColor: 'rgba(54, 162, 235, 0.2)', tension: 0.4 }
    ]
};
let socChartData = {
    labels: [],
    datasets: [
        { label: 'EV 1 SoC', data: [], borderColor: 'rgb(75, 192, 192)', backgroundColor: 'rgba(75, 192, 192, 0.2)', tension: 0.4 },
        { label: 'EV 2 SoC', data: [], borderColor: 'rgb(255, 99, 132)', backgroundColor: 'rgba(255, 99, 132, 0.2)', tension: 0.4 },
        { label: 'EV 3 SoC', data: [], borderColor: 'rgb(54, 162, 235)', backgroundColor: 'rgba(54, 162, 235, 0.2)', tension: 0.4 }
    ]
};

function initCharts() {
    const powerCtx = document.getElementById('powerChart');
    if (powerCtx) {
        powerChart = new Chart(powerCtx, {
            type: 'line', data: powerChartData,
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, title: { display: true, text: 'Power (kW)' } } } }
        });
    }
    const socCtx = document.getElementById('socChart');
    if (socCtx) {
        socChart = new Chart(socCtx, {
            type: 'line', data: socChartData,
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 100, title: { display: true, text: 'SoC (%)' } } } }
        });
    }
}

function updatePowerChart(chargers) {
    if (!powerChart) return;
    const timeLabel = new Date().toLocaleTimeString();
    powerChartData.labels.push(timeLabel);
    chargers.forEach((charger, index) => { powerChartData.datasets[index].data.push(charger.current_power / 1000); });
    if (powerChartData.labels.length > 20) {
        powerChartData.labels.shift();
        powerChartData.datasets.forEach(dataset => dataset.data.shift());
    }
    powerChart.update('none');
}

function updateSoCChart(evs) {
    if (!socChart) return;
    const timeLabel = new Date().toLocaleTimeString();
    socChartData.labels.push(timeLabel);
    evs.forEach((ev, index) => { socChartData.datasets[index].data.push(ev.current_soc); });
    if (socChartData.labels.length > 20) {
        socChartData.labels.shift();
        socChartData.datasets.forEach(dataset => dataset.data.shift());
    }
    socChart.update('none');
}

function updatePowerSummary(chargers) {
    let totalPower = 0, chargingPower = 0, v2gPower = 0;
    chargers.forEach(charger => {
        const power = charger.current_power / 1000;
        totalPower += Math.abs(power);
        if (power > 0) chargingPower += power;
        else if (power < 0) v2gPower += Math.abs(power);
    });
    document.getElementById('totalPower').textContent = totalPower.toFixed(2) + ' kW';
    document.getElementById('chargingPower').textContent = chargingPower.toFixed(2) + ' kW';
    document.getElementById('v2gPower').textContent = v2gPower.toFixed(2) + ' kW';
}

document.addEventListener('DOMContentLoaded', () => { initCharts(); });