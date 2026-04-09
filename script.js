// Chart instances to destroy and recreate
let allocationChartObj = null;
let projectionChartObj = null;

// Handle Goal Dropdown toggling
document.getElementById('goal').addEventListener('change', function(e) {
    const targetGroup = document.getElementById('target-amount-group');
    if (e.target.value !== 'General Wealth') {
        targetGroup.style.display = 'block';
    } else {
        targetGroup.style.display = 'none';
        document.getElementById('target_amount').value = 0;
    }
});

// Form Submission
document.getElementById('advisor-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    // Gather UI elements
    const submitBtn = document.querySelector('.btn-primary');
    submitBtn.innerHTML = 'Analyzing... <span>⏳</span>';
    submitBtn.disabled = true;

    const data = {
        age: parseInt(document.getElementById('age').value),
        income: parseFloat(document.getElementById('income').value),
        amount: parseFloat(document.getElementById('amount').value),
        duration: parseInt(document.getElementById('duration').value),
        goal: document.getElementById('goal').value,
        target_amount: parseFloat(document.getElementById('target_amount').value || 0),
        risk_tolerance: document.getElementById('risk').value
    };

    try {
        const response = await fetch('http://127.0.0.1:8000/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if(!response.ok) throw new Error("API Connection Failed");
        const result = await response.json();
        
        renderDashboard(result);

    } catch (error) {
        console.error(error);
        alert('Failed to connect to AI Advisor Engine. Make sure the backend is running.');
    } finally {
        submitBtn.innerHTML = 'Generate Portfolio <span>→</span>';
        submitBtn.disabled = false;
    }
});

function renderDashboard(data) {
    document.getElementById('dashboard').style.display = 'block';
    
    // 1. Risk Badge
    const badge = document.getElementById('risk-badge');
    badge.textContent = `${data.risk_level} Risk`;
    badge.className = 'risk-badge'; 
    if(data.risk_level === 'Low') badge.classList.add('risk-low');
    else if(data.risk_level === 'Medium') badge.classList.add('risk-med');
    else badge.classList.add('risk-high');

    // 2. Explanations & Goals
    document.getElementById('ai-text').textContent = data.explanation;
    document.getElementById('goal-suggestion-text').textContent = data.goal_plan.suggestion;

    // 3. Asset List
    const assetsList = document.getElementById('assets-list');
    assetsList.innerHTML = ''; // clear
    const colors = {'Stocks': '#3B82F6', 'Mutual Funds': '#8B5CF6', 'Bonds': '#10B981'};
    
    for (const [category, arr] of Object.entries(data.assets)) {
        arr.forEach(asset => {
            if(asset.percentage <= 0) return;
            const div = document.createElement('div');
            div.className = 'asset-item';
            div.style.borderLeftColor = colors[category];
            div.innerHTML = `
                <div class="asset-header">
                    <span class="asset-name">${asset.name}</span>
                    <span class="asset-alloc">${asset.percentage}%</span>
                </div>
                <div class="asset-reason">${asset.reason}</div>
            `;
            assetsList.appendChild(div);
        });
    }

    // 4. Update Projection Metrics
    document.getElementById('val-1y').textContent = `$${data.projections.year_1.toLocaleString()}`;
    document.getElementById('val-5y').textContent = `$${data.projections.year_5.toLocaleString()}`;

    // 5. Render Charts
    renderCharts(data);
    
    // Scroll to dashboard smoothly
    document.getElementById('dashboard').scrollIntoView({ behavior: 'smooth' });
}

function renderCharts(data) {
    Chart.defaults.color = '#94A3B8';
    Chart.defaults.font.family = "'Outfit', sans-serif";

    // Allocation Pie Chart
    const allocCtx = document.getElementById('allocationChart').getContext('2d');
    if(allocationChartObj) allocationChartObj.destroy();
    
    allocationChartObj = new Chart(allocCtx, {
        type: 'doughnut',
        data: {
            labels: ['Stocks', 'Mutual Funds', 'Bonds'],
            datasets: [{
                data: [data.allocation['Stocks'], data.allocation['Mutual Funds'], data.allocation['Bonds']],
                backgroundColor: ['#3B82F6', '#8B5CF6', '#10B981'],
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right' }
            },
            cutout: '70%'
        }
    });

    // Projection Line Chart
    const projCtx = document.getElementById('projectionChart').getContext('2d');
    if(projectionChartObj) projectionChartObj.destroy();
    
    // Gradient fill for line chart
    let gradient = projCtx.createLinearGradient(0, 0, 0, 250);
    gradient.addColorStop(0, 'rgba(59, 130, 246, 0.5)');
    gradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

    projectionChartObj = new Chart(projCtx, {
        type: 'line',
        data: {
            labels: data.projections.chart_years.map(y => `Year ${y}`),
            datasets: [{
                label: 'Portfolio Value ($)',
                data: data.projections.chart_data,
                borderColor: '#3B82F6',
                backgroundColor: gradient,
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#fff',
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { callback: (val) => '$' + val.toLocaleString() }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
}

// Chatbot functionality
const chatToggle = document.getElementById('chat-toggle');
const chatWindow = document.getElementById('chat-window');
const closeChat = document.getElementById('close-chat');
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const chatSend = document.getElementById('chat-send');

chatToggle.addEventListener('click', () => {
    chatWindow.style.display = chatWindow.style.display === 'flex' ? 'none' : 'flex';
});

closeChat.addEventListener('click', () => {
    chatWindow.style.display = 'none';
});

async function sendMessage() {
    const text = chatInput.value.trim();
    if (!text) return;

    // Append user message
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message user';
    msgDiv.textContent = text;
    chatMessages.appendChild(msgDiv);
    
    chatInput.value = '';
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // Append loading...
    const botDiv = document.createElement('div');
    botDiv.className = 'message bot';
    botDiv.textContent = '...';
    chatMessages.appendChild(botDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch('http://127.0.0.1:8000/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });
        const result = await response.json();
        botDiv.textContent = result.reply;
    } catch (e) {
        botDiv.textContent = "Error: Could not connect to the advisor.";
    }
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

chatSend.addEventListener('click', sendMessage);
chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});
