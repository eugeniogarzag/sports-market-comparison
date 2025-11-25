import marimo

__generated_with = "0.18.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import requests
    import datetime as dt
    import pandas as pd
    import altair as alt
    return alt, dt, mo, pd, requests


@app.cell
def _():
    return


@app.cell
def _(mo):
    # Interactive controls
    refresh_button = mo.ui.button(label="🔄 Refresh Data", kind="success")
    time_filter = mo.ui.number(
        start=1,
        stop=17520,  # Max 2 years
        value=8760,  # 1 year default
        label="Time window (hours)",
        step=1
    )
    return refresh_button, time_filter


@app.cell
def _(time_filter):
    time_filter
    return


@app.cell
def _(refresh_button):
    refresh_button
    return


@app.cell
def _(dt, refresh_button, requests, time_filter):
    # Trigger data fetch when button is clicked or time filter changes
    _ = refresh_button.value
    _ = time_filter.value

    def fetch_polymarket_data(hours=time_filter):
        """Fetch Polymarket sports markets data"""
        try:
            print("Fetching Polymarket sports metadata...")
            # Step 1: Get sports metadata with tag IDs
            sports_url = "https://gamma-api.polymarket.com/sports"
            sports_response = requests.get(sports_url, timeout=10)

            if sports_response.status_code != 200:
                return {"error": f"Sports API returned {sports_response.status_code}"}

            sports_data = sports_response.json()

            # Create a mapping of tag_id -> sport name
            tag_to_sport = {}
            for sport in sports_data:
                sport_name = sport.get('sport', 'unknown')
                tags = sport.get('tags', '')
                if tags:
                    tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
                    for tag in tag_list:
                        tag_to_sport[tag] = sport_name

            # Step 2: Extract all tag IDs
            all_tag_ids = set(tag_to_sport.keys())
            print(f"Found {len(all_tag_ids)} unique sports tag IDs")

            # Calculate time window
            now = dt.datetime.now(dt.timezone.utc)
            time_limit = now + dt.timedelta(hours=hours)

            # Step 3: Fetch events for each tag ID
            total_liquidity = 0
            market_count = 0
            all_markets = []
            seen_event_ids = set()
            sport_breakdown = {}

            # Query events using tag IDs (limit to avoid too many requests)
            # Sort tags to ensure consistent results
            sorted_tag_ids = sorted(list(all_tag_ids))
            for tag_id in sorted_tag_ids[:30]:
                events_url = "https://gamma-api.polymarket.com/events"
                params = {
                    "tag_id": tag_id,
                    "limit": 50,
                    "closed": "false",
                    "active": "true",
                    "end_date_max": time_limit.isoformat()  # Filter by end date at API level
                }

                events_response = requests.get(events_url, params=params, timeout=10)
                if events_response.status_code == 200:
                    events = events_response.json()
                    sport_name = tag_to_sport.get(tag_id, 'unknown')

                    for event in events:
                        event_id = event.get('id')

                        # Track unique events
                        if event_id in seen_event_ids:
                            continue
                        seen_event_ids.add(event_id)

                        # Initialize sport breakdown if needed
                        if sport_name not in sport_breakdown:
                            sport_breakdown[sport_name] = {
                                'count': 0,
                                'liquidity': 0,
                                'events': 0
                            }

                        sport_breakdown[sport_name]['events'] += 1

                        # Get markets for this event
                        markets = event.get('markets', [])
                        for market in markets:
                            market_liquidity = float(market.get('liquidity', 0))
                            total_liquidity += market_liquidity
                            market_count += 1

                            sport_breakdown[sport_name]['count'] += 1
                            sport_breakdown[sport_name]['liquidity'] += market_liquidity

                            # Store market details
                            all_markets.append({
                                'sport': sport_name.upper(),
                                'event': event.get('title', 'Unknown'),
                                'question': market.get('question', 'Unknown'),
                                'liquidity': market_liquidity,
                                'end_date': event.get('endDate', '')
                            })

            print(f"Found {len(seen_event_ids)} events, {market_count} markets")

            return {
                "count": market_count,
                "liquidity": total_liquidity,
                "events": len(seen_event_ids),
                "breakdown": sport_breakdown,
                "markets": all_markets
            }

        except Exception as e:
            print(f"Polymarket Exception: {e}")
            return {"error": str(e)}

    def fetch_kalshi_data(hours=time_filter):
        """Fetch Kalshi sports markets data with time filtering"""
        try:
            print(f"Fetching Kalshi sports series (filtering for markets closing within {hours} hours)...")
            base_url = "https://api.elections.kalshi.com/trade-api/v2"

            # Calculate cutoff time
            from datetime import datetime, timedelta, timezone
            cutoff_time = datetime.now(timezone.utc) + timedelta(hours=hours)

            # Step 1: Get all series and filter for sports
            series_url = f"{base_url}/series"
            series_response = requests.get(series_url, params={"limit": 1000}, timeout=10)

            if series_response.status_code != 200:
                return {"error": f"Kalshi series API returned {series_response.status_code}"}

            series_list = series_response.json().get('series', [])

            # Filter for sports-related series
            sports_keywords = ['football', 'basketball', 'soccer', 'hockey', 'baseball', 
                             'nfl', 'nba', 'nhl', 'mlb', 'mls', 'ncaa', 'golf', 'tennis',
                             'ufc', 'boxing', 'f1', 'nascar', 'motorsport']

            sports_series = []
            for s in series_list:
                title = s.get('title', '').lower()
                ticker = s.get('ticker', '')

                if any(keyword in title for keyword in sports_keywords):
                    sports_series.append({
                        'ticker': ticker,
                        'title': s.get('title', 'Unknown')
                    })

            print(f"Found {len(sports_series)} sports series")

            # Step 2: Fetch markets for each sports series (limit to avoid too many requests)
            total_liquidity = 0
            sport_breakdown = {}
            all_markets = []
            seen_tickers = set()
            seen_events = set()  # Track unique events

            # Categorize series by sport type
            def categorize_sport(title):
                title_lower = title.lower()
                if 'football' in title_lower or 'nfl' in title_lower:
                    return 'Football'
                elif 'basketball' in title_lower or 'nba' in title_lower or 'ncaa' in title_lower:
                    return 'Basketball'
                elif 'hockey' in title_lower or 'nhl' in title_lower:
                    return 'Hockey'
                elif 'soccer' in title_lower or 'mls' in title_lower:
                    return 'Soccer'
                elif 'baseball' in title_lower or 'mlb' in title_lower:
                    return 'Baseball'
                elif 'golf' in title_lower:
                    return 'Golf'
                elif 'ufc' in title_lower or 'boxing' in title_lower:
                    return 'Combat Sports'
                elif 'f1' in title_lower or 'nascar' in title_lower or 'motorsport' in title_lower:
                    return 'Motorsport'
                else:
                    return 'Other Sports'

            # Process series (limit to first 60 to avoid rate limits)
            # Sort series by ticker to ensure consistent results
            sports_series.sort(key=lambda x: x['ticker'])
            for series_info in sports_series[:60]:
                series_ticker = series_info['ticker']
                series_title = series_info['title']
                sport_category = categorize_sport(series_title)
                
                # Query markets for this series with time filtering
                markets_url = f"{base_url}/markets"
                
                # Convert cutoff times to Unix timestamps for API
                now_ts = int(datetime.now(timezone.utc).timestamp())
                cutoff_ts = int(cutoff_time.timestamp())
                
                params = {
                    "limit": 100,
                    "status": "open",
                    "series_ticker": series_ticker,
                    "min_close_ts": now_ts,  # Markets closing after now
                    "max_close_ts": cutoff_ts  # Markets closing before cutoff
                }

                try:
                    response = requests.get(markets_url, params=params, timeout=10)

                    if response.status_code == 200:
                        data = response.json()
                        markets = data.get("markets", [])

                        markets_before_filter = len(markets)
                        markets_filtered_by_time = 0

                        if markets:
                            print(f"Found {len(markets)} markets for {series_ticker}")

                        # Initialize sport breakdown if needed
                        if sport_category not in sport_breakdown:
                            sport_breakdown[sport_category] = {
                                'count': 0,
                                'liquidity': 0,
                                'events': 0
                            }

                        for market in markets:
                            ticker = market.get('ticker', '')
                            event_ticker = market.get('event_ticker', '')
                            close_time_str = market.get('close_time', '')

                            # Skip duplicates
                            if ticker in seen_tickers:
                                continue
                            seen_tickers.add(ticker)

                            # Track unique events
                            if event_ticker and event_ticker not in seen_events:
                                seen_events.add(event_ticker)
                                sport_breakdown[sport_category]['events'] += 1

                            # Kalshi returns liquidity in cents, convert to dollars
                            liquidity_cents = market.get('liquidity', 0)
                            liquidity = liquidity_cents / 100.0

                            sport_breakdown[sport_category]['count'] += 1
                            sport_breakdown[sport_category]['liquidity'] += liquidity
                            total_liquidity += liquidity

                            # Store market details
                            all_markets.append({
                                'sport': sport_category,
                                'event': event_ticker,
                                'question': market.get('title', 'Unknown'),
                                'liquidity': liquidity,
                                'ticker': ticker,
                                'close_time': close_time_str
                            })

                except Exception as e:
                    print(f"Error fetching markets for {series_ticker}: {e}")
                    continue

            print(f"Total: {len(all_markets)} Kalshi sports markets, {len(seen_events)} unique events")

            return {
                "count": len(all_markets),
                "liquidity": total_liquidity,
                "events": len(seen_events),
                "breakdown": sport_breakdown,
                "markets": all_markets
            }

        except Exception as e:
            print(f"Kalshi Exception: {e}")
            import traceback
            traceback.print_exc()
            return {"error": str(e)}

    # Fetch data from both platforms
    polymarket_data = fetch_polymarket_data(hours=time_filter.value)
    kalshi_data = fetch_kalshi_data(hours=time_filter.value)
    return kalshi_data, polymarket_data


@app.cell
def _():
    return


@app.cell
def _(kalshi_data, mo, polymarket_data):
    # Create side-by-side summary displays

    # Polymarket summary
    if "error" in polymarket_data:
        poly_summary = mo.callout(
            mo.md(f"""
            ### 🔵 Polymarket

            ⚠️ **Error:** {polymarket_data['error']}
            """),
            kind="info"
        )
    else:
        poly_summary = mo.callout(
            mo.md(f"""
            ### 🔵 Polymarket

            | Metric | Value |
            |--------|-------|
            | **Active Markets** | {polymarket_data['count']:,} |
            | **Total Liquidity** | ${polymarket_data['liquidity']:,.2f} |
            | **Unique Events** | {polymarket_data['events']:,} |
            """),
            kind="info"
        )

    # Kalshi summary
    if "error" in kalshi_data:
        kalshi_summary = mo.callout(
            mo.md(f"""
            ### 🟢 Kalshi

            ⚠️ **Error:** {kalshi_data['error']}
            """),
            kind="success"
        )
    else:
        kalshi_summary = mo.callout(
            mo.md(f"""
            ### 🟢 Kalshi

            | Metric | Value |
            |--------|-------|
            | **Active Markets** | {kalshi_data['count']:,} |
            | **Total Liquidity** | ${kalshi_data['liquidity']:,.2f} |
            | **Unique Events** | {kalshi_data.get('events', 0):,} |
            """),
            kind="success"
        )

    # Display side by side
    summary_comparison = mo.hstack([poly_summary, kalshi_summary], justify="space-around", widths="equal")

    return (summary_comparison,)


@app.cell
def _(summary_comparison):
    summary_comparison
    return


@app.cell
def _():
    return


@app.cell
def _(kalshi_data, mo, pd, polymarket_data):
    # Create side-by-side breakdown tables

    # Polymarket breakdown
    if "error" not in polymarket_data and polymarket_data.get('breakdown'):
        poly_breakdown_df = pd.DataFrame([
            {
                'Sport': sport.upper(),
                'Markets': stats['count'],
                'Events': stats['events'],
                'Liquidity': f"${stats['liquidity']:,.0f}"
            }
            for sport, stats in sorted(
                polymarket_data['breakdown'].items(),
                key=lambda x: x[1]['liquidity'],
                reverse=True
            )
        ])

        poly_breakdown = mo.vstack([
            mo.md("### 🔵 Polymarket"),
            mo.ui.table(poly_breakdown_df, selection=None)
        ])
    else:
        poly_breakdown_df = pd.DataFrame()
        poly_breakdown = mo.md("### 🔵 Polymarket\n\nNo data available")

    # Kalshi breakdown
    if "error" not in kalshi_data and kalshi_data.get('breakdown'):
        kalshi_breakdown_df = pd.DataFrame([
            {
                'Sport': sport,
                'Markets': stats['count'],
                'Events': stats.get('events', 0),
                'Liquidity': f"${stats['liquidity']:,.0f}"
            }
            for sport, stats in sorted(
                kalshi_data['breakdown'].items(),
                key=lambda x: x[1]['liquidity'],
                reverse=True
            )
        ])

        kalshi_breakdown = mo.vstack([
            mo.md("### 🟢 Kalshi"),
            mo.ui.table(kalshi_breakdown_df, selection=None)
        ])
    else:
        kalshi_breakdown_df = pd.DataFrame()
        kalshi_breakdown = mo.md("### 🟢 Kalshi\n\nNo data available")

    # Display side by side
    breakdown_comparison = mo.hstack([poly_breakdown, kalshi_breakdown], justify="space-around", widths="equal")

    return (breakdown_comparison,)


@app.cell
def _(breakdown_comparison):
    breakdown_comparison
    return


@app.cell
def _():
    return


@app.cell
def _(alt, kalshi_data, mo, pd, polymarket_data):
    # Create side-by-side visualizations

    # Polymarket charts
    if "error" not in polymarket_data and polymarket_data.get('breakdown'):
        poly_chart_data = pd.DataFrame([
            {
                'Sport': sport.upper(),
                'Liquidity': stats['liquidity'],
                'Markets': stats['count']
            }
            for sport, stats in polymarket_data['breakdown'].items()
        ]).sort_values('Liquidity', ascending=False)

        poly_liquidity_chart = alt.Chart(poly_chart_data).mark_bar(color='#4A90E2').encode(
            x=alt.X('Liquidity:Q', title='Liquidity ($)'),
            y=alt.Y('Sport:N', sort='-x', title=None),
            tooltip=['Sport', alt.Tooltip('Liquidity:Q', format='$,.0f'), 'Markets']
        ).properties(
            title='🔵 Polymarket - Liquidity by Sport',
            height=300,
            width=350
        )
    else:
        poly_chart_data = pd.DataFrame()
        poly_liquidity_chart = alt.Chart(pd.DataFrame({'x': [0], 'y': [0]})).mark_text(text='No data').properties(width=350, height=300)

    # Kalshi charts
    if "error" not in kalshi_data and kalshi_data.get('breakdown'):
        kalshi_chart_data = pd.DataFrame([
            {
                'Sport': sport,
                'Liquidity': stats['liquidity'],
                'Markets': stats['count']
            }
            for sport, stats in kalshi_data['breakdown'].items()
        ]).sort_values('Liquidity', ascending=False)

        kalshi_liquidity_chart = alt.Chart(kalshi_chart_data).mark_bar(color='#50C878').encode(
            x=alt.X('Liquidity:Q', title='Liquidity ($)'),
            y=alt.Y('Sport:N', sort='-x', title=None),
            tooltip=['Sport', alt.Tooltip('Liquidity:Q', format='$,.0f'), 'Markets']
        ).properties(
            title='🟢 Kalshi - Liquidity by Sport',
            height=300,
            width=350
        )
    else:
        kalshi_chart_data = pd.DataFrame()
        kalshi_liquidity_chart = alt.Chart(pd.DataFrame({'x': [0], 'y': [0]})).mark_text(text='No data').properties(width=350, height=300)

    # Display side by side
    charts_comparison = mo.hstack([poly_liquidity_chart, kalshi_liquidity_chart], justify="space-around")

    return (charts_comparison,)


@app.cell
def _(charts_comparison):
    charts_comparison
    return


@app.cell
def _():
    return


@app.cell
def _(kalshi_data, mo, pd, polymarket_data):
    # Create side-by-side market detail tables

    # Polymarket markets
    if "error" not in polymarket_data and polymarket_data.get('markets'):
        poly_markets_df = pd.DataFrame(polymarket_data['markets'])
        # Sort by liquidity descending
        poly_markets_df = poly_markets_df.sort_values('liquidity', ascending=False)
        # Format liquidity
        poly_markets_df['liquidity_formatted'] = poly_markets_df['liquidity'].apply(lambda x: f"${x:,.2f}")
        # Select and rename columns for display
        poly_display_df = poly_markets_df[['sport', 'event', 'question', 'liquidity_formatted']].copy()
        poly_display_df.columns = ['Sport', 'Event', 'Question', 'Liquidity']

        poly_markets_table = mo.vstack([
            mo.md("### 🔵 Polymarket Markets (Top by Liquidity)"),
            mo.ui.table(poly_display_df.head(50), selection=None)
        ])
    else:
        poly_markets_table = mo.md("### 🔵 Polymarket Markets\n\nNo data available")

    # Kalshi markets
    if "error" not in kalshi_data and kalshi_data.get('markets'):
        kalshi_markets_df = pd.DataFrame(kalshi_data['markets'])
        # Sort by liquidity descending
        kalshi_markets_df = kalshi_markets_df.sort_values('liquidity', ascending=False)
        # Format liquidity
        kalshi_markets_df['liquidity_formatted'] = kalshi_markets_df['liquidity'].apply(lambda x: f"${x:,.2f}")
        # Select and rename columns for display
        kalshi_display_df = kalshi_markets_df[['sport', 'event', 'question', 'liquidity_formatted']].copy()
        kalshi_display_df.columns = ['Sport', 'Event', 'Question', 'Liquidity']

        kalshi_markets_table = mo.vstack([
            mo.md("### 🟢 Kalshi Markets (Top by Liquidity)"),
            mo.ui.table(kalshi_display_df.head(50), selection=None)
        ])
    else:
        kalshi_markets_table = mo.md("### 🟢 Kalshi Markets\n\nNo data available")

    # Display side by side
    markets_comparison = mo.hstack([poly_markets_table, kalshi_markets_table], justify="space-around", widths="equal")

    return (markets_comparison,)


@app.cell
def _(markets_comparison):
    markets_comparison
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
