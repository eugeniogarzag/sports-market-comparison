const kalshiContainer = document.querySelector('#kalshi-stats .content');
const polymarketContainer = document.querySelector('#polymarket-stats .content');
const refreshBtn = document.getElementById('refresh-btn');
const errorMsg = document.getElementById('error-msg');

async function fetchStats() {
    refreshBtn.disabled = true;
    errorMsg.textContent = '';
    kalshiContainer.innerHTML = '<p class="loading">Kalshi temporarily disabled</p>';
    polymarketContainer.innerHTML = '<p class="loading">Loading...</p>';

    try {
        const polyRes = await fetch('/api/polymarket');
        const polyData = await polyRes.json();

        if (polyData.error) throw new Error(`Polymarket: ${polyData.error}`);

        kalshiContainer.innerHTML = '<p style="color: #666;">Kalshi integration coming soon...</p>';
        renderStats(polymarketContainer, polyData);

    } catch (error) {
        console.error(error);
        errorMsg.textContent = `Error: ${error.message}`;
        polymarketContainer.innerHTML = '<p class="error">Failed to load</p>';
    } finally {
        refreshBtn.disabled = false;
    }
}

function renderStats(container, data) {
    const liquidity = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(data.liquidity);
    
    let html = `
        <div class="stat-row">
            <span class="label">Active Sports Markets (24h):</span>
            <span>${data.count}</span>
        </div>
        <div class="stat-row">
            <span class="label">Total Liquidity:</span>
            <span>${liquidity}</span>
        </div>
    `;
    
    // Add breakdown by sport if available
    if (data.breakdown) {
        html += '<div style="margin-top: 20px; padding-top: 15px; border-top: 1px solid #eee;">';
        html += '<h3 style="margin: 0 0 10px 0; font-size: 0.9em; color: #666;">Breakdown by Sport</h3>';
        
        for (const [sport, stats] of Object.entries(data.breakdown)) {
            const sportLiquidity = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', notation: 'compact' }).format(stats.liquidity);
            html += `
                <div style="display: flex; justify-content: space-between; padding: 5px 0; font-size: 0.9em;">
                    <span style="text-transform: uppercase; font-weight: 500;">${sport}</span>
                    <span style="color: #666;">${stats.count} markets • ${sportLiquidity}</span>
                </div>
            `;
        }
        html += '</div>';
    }
    
    container.innerHTML = html;
}

refreshBtn.addEventListener('click', fetchStats);

// Initial load
fetchStats();
