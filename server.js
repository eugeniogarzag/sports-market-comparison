import express from 'express';
import axios from 'axios';
import dotenv from 'dotenv';
import path from 'path';
import { fileURLToPath } from 'url';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;
const __dirname = path.dirname(fileURLToPath(import.meta.url));

app.use(express.static(path.join(__dirname, 'public')));
app.use(express.json());

console.log('Kalshi Key Present:', !!process.env.VITE_KALSHI_API_KEY);

// Kalshi API Proxy
app.get('/api/kalshi', async (req, res) => {
    console.log('Fetching Kalshi data...');
    try {
        const apiKey = process.env.VITE_KALSHI_API_KEY;
        if (!apiKey) {
            return res.status(500).json({ error: 'Kalshi API Key missing' });
        }

        // Simplified Kalshi fetch - assuming public endpoint or simple auth for MVP
        // Note: Production Kalshi often needs RSA signing, but we'll try the basic key auth first
        // or fetch from a public market endpoint if available.
        const response = await axios.get('https://trading-api.kalshi.com/v1/markets', {
            headers: { 'Authorization': `Bearer ${apiKey}` },
            params: { limit: 100, status: 'active' }
        });

        const markets = response.data.markets.filter(m => 
            m.category === 'Sports' || m.category === 'MLB' || m.category === 'NBA' || m.category === 'NFL'
        );

        const liquidity = markets.reduce((sum, m) => sum + (m.liquidity || 0), 0);

        res.json({
            count: markets.length,
            liquidity: liquidity,
            markets: markets.map(m => ({
                id: m.ticker,
                event: m.event_ticker,
                question: m.title,
                liquidity: m.liquidity
            }))
        });
    } catch (error) {
        console.error('Kalshi Error:', error.message);
        res.status(500).json({ error: 'Failed to fetch Kalshi data', details: error.message });
    }
});

// Polymarket API Proxy
app.get('/api/polymarket', async (req, res) => {
    console.log('Fetching Polymarket data...');
    try {
        const response = await axios.get('https://gamma-api.polymarket.com/events', {
            params: {
                limit: 50,
                active: true,
                closed: false
            }
        });

        const events = response.data.filter(e => {
            const slug = e.slug.toLowerCase();
            return slug.includes('nfl') || slug.includes('nba') || slug.includes('mlb') || slug.includes('soccer') || slug.includes('sport');
        });

        let totalLiquidity = 0;
        let marketCount = 0;

        events.forEach(e => {
            e.markets.forEach(m => {
                marketCount++;
                totalLiquidity += Number(m.liquidity || 0);
            });
        });

        res.json({
            count: marketCount,
            liquidity: totalLiquidity,
            events: events.map(e => ({
                title: e.title,
                marketCount: e.markets.length
            }))
        });
    } catch (error) {
        console.error('Polymarket Error:', error.message);
        res.status(500).json({ error: 'Failed to fetch Polymarket data', details: error.message });
    }
});

app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
});
