# Sports Market Comparison

A reactive [Marimo](https://marimo.io) notebook that compares sports prediction market statistics from **Polymarket** and **Kalshi** side-by-side.

## Features

- 📊 **Side-by-Side Comparison**: View stats for Polymarket and Kalshi together.
- ⏱️ **Interactive Time Filtering**: Filter markets by close time (default: 1 year/8760 hours).
- 💰 **Liquidity Analysis**: Breakdown of liquidity and market counts by sport.
- 📈 **Visualizations**: Charts comparing liquidity across different sports.
- 📋 **Detailed Data**: Top 50 markets for each platform sorted by liquidity.
- 🔄 **Real-time Data**: Fetches live data from public APIs.

## Tech Stack

- **Framework**: [Marimo](https://marimo.io) (Reactive Python Notebooks)
- **Data Processing**: Pandas
- **Visualization**: Altair
- **APIs**: Polymarket Gamma API, Kalshi Trade API v2

## Installation & Usage

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/sports-market-comparison.git
   cd sports-market-comparison
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the notebook:**
   ```bash
   marimo edit sports_markets.py
   ```
   This will open the notebook in your browser (usually at `http://localhost:2718`).

## Project Structure

```
/
├── sports_markets.py   # Main Marimo notebook file
├── requirements.txt    # Python dependencies
└── README.md
```

## How It Works

1. **Polymarket**: Fetches events from the Gamma API, filtering by tag (sport) and end date.
2. **Kalshi**: Fetches series from the Trade API, filters for sports-related tickers, and then queries markets with time filtering.
3. **Normalization**: Standardizes data from both platforms (e.g., converting Kalshi cents to dollars).
4. **Display**: Renders interactive UI components, charts, and tables using Marimo's UI library.
