# Sports Market Comparison

A web application that displays sports prediction market statistics from Polymarket, showing markets closing in the next 24 hours with breakdown by sport.

![App Screenshot](https://github.com/user/repo/blob/main/screenshot.png)

## Features

- 📊 Real-time sports market data from Polymarket
- ⏰ Filters for events closing in the next 24 hours
- 🏀 Breakdown by sport (NBA, NFL, MLB, NHL, etc.)
- 💰 Total liquidity tracking
- 🏷️ Tag-based search using Polymarket's `/sports` endpoint

## Tech Stack

- **Backend**: Python + Flask
- **Frontend**: Vanilla HTML + JavaScript
- **API**: Polymarket public API

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/sports-market-comparison.git
cd sports-market-comparison
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the server:
```bash
python app.py
```

4. Open your browser to `http://localhost:3000`

## How It Works

1. **Fetch Sports Metadata**: Gets all sports and their tag IDs from `/sports` endpoint
2. **Query by Tags**: Fetches events for each sport tag
3. **Filter by Time**: Only shows events closing in next 24 hours
4. **Aggregate Data**: Calculates total markets, liquidity, and breakdown by sport

## Project Structure

```
/
├── app.py              # Flask server with Polymarket integration
├── requirements.txt    # Python dependencies
├── public/
│   ├── index.html     # Simple stats UI
│   └── script.js      # Data fetching logic
└── README.md
```

## API Endpoints

- `GET /` - Main application page
- `GET /api/polymarket` - Returns sports market data with breakdown

## Example Response

```json
{
  "count": 255,
  "liquidity": 7138101.47,
  "events": 45,
  "breakdown": {
    "nba": {
      "count": 120,
      "liquidity": 3900000,
      "events": 20
    },
    "nhl": {
      "count": 27,
      "liquidity": 2000000,
      "events": 10
    }
  }
}
```

## License

MIT
