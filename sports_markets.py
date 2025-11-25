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
    return alt, mo, pd, requests


@app.cell
def _(mo):
    # Interactive controls
    refresh_button = mo.ui.button(label="🔄 Refresh Data", kind="success")
    days_filter = mo.ui.number(
        start=1,
        stop=365,  # Max 1 year
        value=30,  # 30 days default
        label="Show markets closing within (days)",
        step=1
    )
    return days_filter, refresh_button


@app.cell
def _(days_filter):
    days_filter
    return


@app.cell
def _(refresh_button):
    refresh_button
    return


@app.cell
def _(days_filter, refresh_button):
    # Trigger data fetch when button is clicked or days filter changes
    _ = refresh_button.value
    _ = days_filter.value
    return


@app.cell
def _(days_filter, requests):
    def fetch_polymarket_data(days=days_filter):
        """Fetch Polymarket sports markets data (active markets only)"""
        try:
            print("Fetching Polymarket sports metadata...")

            # Calculate cutoff date (now + X days)
            from datetime import datetime, timedelta, timezone
            import time
            cutoff_date = datetime.now(timezone.utc) + timedelta(days=days)

            # Step 1: Get sports metadata with tag IDs
            sports_url = "https://gamma-api.polymarket.com/sports"
            sports_response = requests.get(sports_url, timeout=10)

            if sports_response.status_code != 200:
                return {"error": f"Sports API returned {sports_response.status_code}"}

            sports_data = sports_response.json()

            # STEP 1: Count how many sports use each tag
            tag_usage_count = {}
            for sport in sports_data:
                tags = sport.get('tags', '')
                if tags:
                    tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
                    for tag in tag_list:
                        tag_usage_count[tag] = tag_usage_count.get(tag, 0) + 1

            # STEP 2: Create mapping using ONLY unique tags (used by exactly 1 sport)
            tag_to_sport = {}
            for sport in sports_data:
                sport_name = sport.get('sport', 'unknown')
                tags = sport.get('tags', '')
                if tags:
                    tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
                    for tag in tag_list:
                        # Only use tags that are unique to this sport
                        if tag_usage_count.get(tag, 0) == 1:
                            tag_to_sport[tag] = sport_name

            # Step 2: Extract all tag IDs
            all_tag_ids = set(tag_to_sport.keys())
            print(f"Found {len(all_tag_ids)} unique sports tag IDs (filtered from {len(tag_usage_count)} total tags)")

            # Step 3: Fetch events for each tag ID with pagination
            total_volume = 0
            market_count = 0
            all_markets = []
            seen_event_ids = set()
            sport_breakdown = {}
            filtered_count = 0  # Track how many markets were filtered out
            total_events_fetched = 0

            # Query events using tag IDs - PROCESS ALL TAGS with pagination
            sorted_tag_ids = sorted(list(all_tag_ids))
            for tag_idx, tag_id in enumerate(sorted_tag_ids):
                sport_name = tag_to_sport.get(tag_id, 'unknown')
                print(f"Processing tag {tag_idx + 1}/{len(sorted_tag_ids)}: {sport_name} ({tag_id})")

                # Paginate through all events for this tag
                offset = 0
                tag_events_count = 0

                while True:
                    events_url = "https://gamma-api.polymarket.com/events"
                    params = {
                        "tag_id": tag_id,
                        "limit": 100,  # Increased from 50
                        "offset": offset,
                        "closed": "false",
                        "active": "true"
                    }

                    events_response = requests.get(events_url, params=params, timeout=10)

                    if events_response.status_code != 200:
                        print(f"  Warning: API returned {events_response.status_code} for tag {tag_id}")
                        break

                    events = events_response.json()

                    # If no events returned, we've reached the end for this tag
                    if not events:
                        break

                    tag_events_count += len(events)
                    total_events_fetched += len(events)

                    for event in events:
                        event_id = event.get('id')
                        end_date_str = event.get('endDate', '')

                        # Filter by closing date
                        if end_date_str:
                            try:
                                # Parse ISO 8601 date (e.g., "2024-12-01T00:00:00Z")
                                end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                                if end_date > cutoff_date:
                                    filtered_count += 1
                                    continue  # Skip markets closing after cutoff
                            except (ValueError, AttributeError):
                                # If date parsing fails, skip this event
                                continue

                        # Track unique events
                        if event_id in seen_event_ids:
                            continue
                        seen_event_ids.add(event_id)

                        # Initialize sport breakdown if needed
                        if sport_name not in sport_breakdown:
                            sport_breakdown[sport_name] = {
                                'count': 0,
                                'volume': 0,
                                'events': 0
                            }

                        sport_breakdown[sport_name]['events'] += 1

                        # Get markets for this event
                        markets = event.get('markets', [])
                        for market in markets:
                            market_volume = float(market.get('volume', 0))
                            total_volume += market_volume
                            market_count += 1

                            sport_breakdown[sport_name]['count'] += 1
                            sport_breakdown[sport_name]['volume'] += market_volume

                            # Store market details
                            all_markets.append({
                                'sport': sport_name.upper(),
                                'event': event.get('title', 'Unknown'),
                                'question': market.get('question', 'Unknown'),
                                'volume': market_volume,
                                'end_date': end_date_str
                            })

                    # Move to next page
                    offset += 100

                    # Small delay to avoid rate limiting
                    time.sleep(0.05)  # 50ms delay

                if tag_events_count > 0:
                    print(f"  ✓ Fetched {tag_events_count} events for {sport_name}")

            print(f"\nTotal: {len(seen_event_ids)} unique events, {market_count} markets")
            print(f"Filtered out {filtered_count} events closing after {days} days")
            print(f"Processed {len(sorted_tag_ids)} tags")

            return {
                "count": market_count,
                "volume": total_volume,
                "events": len(seen_event_ids),
                "breakdown": sport_breakdown,
                "markets": all_markets
            }

        except Exception as e:
            print(f"Polymarket Exception: {e}")
            import traceback
            traceback.print_exc()
            return {"error": str(e)}
    return (fetch_polymarket_data,)


@app.cell
def _(days_filter, requests):
    def fetch_kalshi_data(days=days_filter):
        """Fetch Kalshi sports markets data (active markets only)"""
        try:
            print("Fetching Kalshi sports series...")
            base_url = "https://api.elections.kalshi.com/trade-api/v2"

            # Calculate cutoff date (now + X days) and convert to Unix timestamp
            from datetime import datetime, timedelta, timezone
            import time
            cutoff_date = datetime.now(timezone.utc) + timedelta(days=days)
            max_close_timestamp = int(cutoff_date.timestamp())  # Convert to Unix timestamp

            # Step 1: Get all series with category "Sports" using cursor pagination
            series_url = f"{base_url}/series"
            all_series = []
            cursor = None

            print("Fetching all sports series with pagination...")
            while True:
                params = {"limit": 1000}
                if cursor:
                    params["cursor"] = cursor

                series_response = requests.get(series_url, params=params, timeout=10)

                if series_response.status_code != 200:
                    return {"error": f"Kalshi series API returned {series_response.status_code}"}

                series_data = series_response.json()
                batch_series = series_data.get('series', [])

                if not batch_series:
                    break

                all_series.extend(batch_series)

                # Check for cursor to continue pagination
                cursor = series_data.get('cursor')
                if not cursor:
                    break

                print(f"  Fetched {len(all_series)} total series so far...")
                time.sleep(0.05)  # Rate limiting

            # Filter for sports series only
            sports_series = [s for s in all_series if s.get('category') == 'Sports']
            print(f"✓ Found {len(sports_series)} sports series out of {len(all_series)} total series")

            # Step 2: Fetch markets for each sports series with server-side timestamp filtering
            total_volume = 0
            sport_breakdown = {}
            all_markets = []
            seen_tickers = set()
            seen_events = set()
            filtered_count = 0  # Track how many markets were filtered out server-side
            skipped_series = 0  # Track series with no markets

            # Process ALL sports series with cursor-based pagination
            sports_series.sort(key=lambda x: x.get('ticker', ''))
            for series_idx, series_info in enumerate(sports_series):
                series_ticker = series_info.get('ticker', '')
                series_title = series_info.get('title', 'Unknown')

                # Try to extract sport category from tags or title
                tags = series_info.get('tags', [])
                sport_category = tags[0] if tags else 'Other Sports'

                print(f"Processing series {series_idx + 1}/{len(sports_series)}: {sport_category} - {series_ticker}")

                # Query markets for this series with cursor pagination and timestamp filter
                markets_url = f"{base_url}/markets"
                cursor = None
                series_markets_count = 0

                while True:
                    params = {
                        "limit": 200,  # Increased from 100
                        "status": "open",
                        "series_ticker": series_ticker,
                        "max_close_ts": max_close_timestamp  # Server-side timestamp filtering
                    }

                    if cursor:
                        params["cursor"] = cursor

                    try:
                        response = requests.get(markets_url, params=params, timeout=10)

                        if response.status_code != 200:
                            print(f"  Warning: API returned {response.status_code}")
                            break

                        data = response.json()
                        markets = data.get("markets", [])

                        if not markets:
                            break  # No more markets

                        series_markets_count += len(markets)

                        # Initialize sport breakdown if needed
                        if sport_category not in sport_breakdown:
                            sport_breakdown[sport_category] = {
                                'count': 0,
                                'volume': 0,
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

                            # Kalshi returns volume as number of contracts
                            volume = market.get('volume', 0)

                            sport_breakdown[sport_category]['count'] += 1
                            sport_breakdown[sport_category]['volume'] += volume
                            total_volume += volume

                            # Store market details
                            all_markets.append({
                                'sport': sport_category,
                                'event': event_ticker,
                                'question': market.get('title', 'Unknown'),
                                'volume': volume,
                                'ticker': ticker,
                                'close_time': close_time_str
                            })

                        # Check for cursor to continue pagination
                        cursor = data.get('cursor')
                        if not cursor:
                            break

                        time.sleep(0.05)  # Rate limiting

                    except Exception as e:
                        print(f"  Error fetching markets for {series_ticker}: {e}")
                        break

                # OPTIMIZATION: If first page had no markets, skip this series
                if series_markets_count == 0:
                    skipped_series += 1
                    continue

                if series_markets_count > 0:
                    print(f"  ✓ Fetched {series_markets_count} markets")

            print(f"\nTotal: {len(all_markets)} Kalshi sports markets, {len(seen_events)} unique events")
            print(f"Processed {len(sports_series)} sports series ({skipped_series} had no markets)")
            print(f"Markets filtered by server (closing within {days} days)")

            return {
                "count": len(all_markets),
                "volume": total_volume,
                "events": len(seen_events),
                "breakdown": sport_breakdown,
                "markets": all_markets
            }

        except Exception as e:
            print(f"Kalshi Exception: {e}")
            import traceback
            traceback.print_exc()
            return {"error": str(e)}
    return (fetch_kalshi_data,)


@app.cell
def _(days_filter, fetch_kalshi_data, fetch_polymarket_data):
    # Fetch data from both platforms
    polymarket_data = fetch_polymarket_data(days=days_filter.value)
    kalshi_data = fetch_kalshi_data(days=days_filter.value)
    return kalshi_data, polymarket_data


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
            | **Total Volume** | ${polymarket_data['volume']:,.2f} |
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
            | **Total Volume** | ${kalshi_data['volume']:,.2f} |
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
                'Volume': f"${stats['volume']:,.0f}"
            }
            for sport, stats in sorted(
                polymarket_data['breakdown'].items(),
                key=lambda x: x[1]['volume'],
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
                'Volume': f"${stats['volume']:,.0f}"
            }
            for sport, stats in sorted(
                kalshi_data['breakdown'].items(),
                key=lambda x: x[1]['volume'],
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
def _(alt, kalshi_data, mo, pd, polymarket_data):
    # Create side-by-side visualizations

    # Polymarket charts
    if "error" not in polymarket_data and polymarket_data.get('breakdown'):
        poly_chart_data = pd.DataFrame([
            {
                'Sport': sport.upper(),
                'Volume': stats['volume'],
                'Markets': stats['count']
            }
            for sport, stats in polymarket_data['breakdown'].items()
        ]).sort_values('Volume', ascending=False)

        poly_volume_chart = alt.Chart(poly_chart_data).mark_bar(color='#4A90E2').encode(
            x=alt.X('Volume:Q', title='Volume ($)'),
            y=alt.Y('Sport:N', sort='-x', title=None),
            tooltip=['Sport', alt.Tooltip('Volume:Q', format='$,.0f'), 'Markets']
        ).properties(
            title='🔵 Polymarket - Volume by Sport',
            height=300,
            width=350
        )
    else:
        poly_chart_data = pd.DataFrame()
        poly_volume_chart = alt.Chart(pd.DataFrame({'x': [0], 'y': [0]})).mark_text(text='No data').properties(width=350, height=300)

    # Kalshi charts
    if "error" not in kalshi_data and kalshi_data.get('breakdown'):
        kalshi_chart_data = pd.DataFrame([
            {
                'Sport': sport,
                'Volume': stats['volume'],
                'Markets': stats['count']
            }
            for sport, stats in kalshi_data['breakdown'].items()
        ]).sort_values('Volume', ascending=False)

        kalshi_volume_chart = alt.Chart(kalshi_chart_data).mark_bar(color='#50C878').encode(
            x=alt.X('Volume:Q', title='Volume ($)'),
            y=alt.Y('Sport:N', sort='-x', title=None),
            tooltip=['Sport', alt.Tooltip('Volume:Q', format='$,.0f'), 'Markets']
        ).properties(
            title='🟢 Kalshi - Volume by Sport',
            height=300,
            width=350
        )
    else:
        kalshi_chart_data = pd.DataFrame()
        kalshi_volume_chart = alt.Chart(pd.DataFrame({'x': [0], 'y': [0]})).mark_text(text='No data').properties(width=350, height=300)

    # Display side by side
    charts_comparison = mo.hstack([poly_volume_chart, kalshi_volume_chart], justify="space-around")
    return (charts_comparison,)


@app.cell
def _(charts_comparison):
    charts_comparison
    return


@app.cell
def _(kalshi_data, mo, pd, polymarket_data):
    # Market details tables

    # Polymarket markets
    if "error" not in polymarket_data and polymarket_data.get('markets'):
        poly_markets_df = pd.DataFrame(polymarket_data['markets'])
        # Sort by volume descending
        poly_markets_df = poly_markets_df.sort_values('volume', ascending=False)
        # Format volume
        poly_markets_df['volume_formatted'] = poly_markets_df['volume'].apply(lambda x: f"${x:,.2f}")
        # Select and rename columns for display
        poly_display_df = poly_markets_df[['sport', 'event', 'question', 'volume_formatted']].copy()
        poly_display_df.columns = ['Sport', 'Event', 'Question', 'Volume']
    
        # Truncate long text to prevent overflow
        poly_display_df['Event'] = poly_display_df['Event'].str[:40] + '...'
        poly_display_df['Question'] = poly_display_df['Question'].str[:50] + '...'

        poly_markets_table = mo.vstack([
            mo.md("### 🔵 Polymarket Markets (Top by Volume)"),
            mo.ui.table(poly_display_df.head(50), selection=None)
        ])
    else:
        poly_markets_table = mo.md("No Polymarket market data available")

    # Kalshi markets
    if "error" not in kalshi_data and kalshi_data.get('markets'):
        kalshi_markets_df = pd.DataFrame(kalshi_data['markets'])
        # Sort by volume descending
        kalshi_markets_df = kalshi_markets_df.sort_values('volume', ascending=False)
        # Format volume
        kalshi_markets_df['volume_formatted'] = kalshi_markets_df['volume'].apply(lambda x: f"{int(x):,}")
        # Select and rename columns for display
        kalshi_display_df = kalshi_markets_df[['sport', 'event', 'question', 'volume_formatted']].copy()
        kalshi_display_df.columns = ['Sport', 'Event', 'Question', 'Volume']
    
        # Truncate long text to prevent overflow
        kalshi_display_df['Event'] = kalshi_display_df['Event'].str[:40] + '...'
        kalshi_display_df['Question'] = kalshi_display_df['Question'].str[:50] + '...'

        kalshi_markets_table = mo.vstack([
            mo.md("### 🟢 Kalshi Markets (Top by Volume)"),
            mo.ui.table(kalshi_display_df.head(50), selection=None)
        ])
    else:
        kalshi_markets_table = mo.md("No Kalshi market data available")

    # Display tables stacked vertically instead of side-by-side
    markets_display = mo.vstack([poly_markets_table, kalshi_markets_table])
    return (markets_display,)


@app.cell
def _(markets_display):
    markets_display
    return


if __name__ == "__main__":
    app.run()
