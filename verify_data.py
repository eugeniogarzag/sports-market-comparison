#!/usr/bin/env python3
"""Test script to verify Polymarket and Kalshi data fetching"""

import requests
import datetime as dt

def fetch_polymarket_data():
    """Fetch Polymarket sports markets data (active markets only)"""
    try:
        print("=" * 60)
        print("TESTING POLYMARKET")
        print("=" * 60)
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
        print(f"✓ Found {len(all_tag_ids)} unique sports tag IDs")

        # Step 3: Fetch events for each tag ID
        total_liquidity = 0
        market_count = 0
        all_markets = []
        seen_event_ids = set()
        sport_breakdown = {}

        # Query events using tag IDs (limit to avoid too many requests)
        sorted_tag_ids = sorted(list(all_tag_ids))
        for i, tag_id in enumerate(sorted_tag_ids[:30]):
            events_url = "https://gamma-api.polymarket.com/events"
            params = {
                "tag_id": tag_id,
                "limit": 50,
                "closed": "false",
                "active": "true"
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

            if (i + 1) % 10 == 0:
                print(f"  Processed {i + 1}/30 tags...")

        print(f"✓ Found {len(seen_event_ids)} events, {market_count} markets")
        print(f"✓ Total liquidity: ${total_liquidity:,.2f}")

        return {
            "count": market_count,
            "liquidity": total_liquidity,
            "events": len(seen_event_ids),
            "breakdown": sport_breakdown
        }

    except Exception as e:
        print(f"❌ Polymarket Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

def fetch_kalshi_data():
    """Fetch Kalshi sports markets data (active markets only)"""
    try:
        print("\n" + "=" * 60)
        print("TESTING KALSHI")
        print("=" * 60)
        print("Fetching Kalshi sports series...")
        base_url = "https://api.elections.kalshi.com/trade-api/v2"

        # Step 1: Get all series with category "Sports"
        series_url = f"{base_url}/series"
        params = {"limit": 1000}
        series_response = requests.get(series_url, params=params, timeout=10)

        if series_response.status_code != 200:
            return {"error": f"Kalshi series API returned {series_response.status_code}"}

        series_data = series_response.json()
        all_series = series_data.get('series', [])
        
        # Filter for sports series only
        sports_series = [s for s in all_series if s.get('category') == 'Sports']
        print(f"✓ Found {len(sports_series)} sports series out of {len(all_series)} total series")

        # Step 2: Fetch markets for each sports series
        total_liquidity = 0
        sport_breakdown = {}
        all_markets = []
        seen_tickers = set()
        seen_events = set()

        # Process series (limit to first 100)
        sports_series.sort(key=lambda x: x.get('ticker', ''))
        for i, series_info in enumerate(sports_series[:100]):
            series_ticker = series_info.get('ticker', '')
            
            # Try to extract sport category from tags or title
            tags = series_info.get('tags', [])
            sport_category = tags[0] if tags else 'Other Sports'
            
            # Query markets for this series
            markets_url = f"{base_url}/markets"
            params = {
                "limit": 100,
                "status": "open",
                "series_ticker": series_ticker
            }

            try:
                response = requests.get(markets_url, params=params, timeout=10)

                if response.status_code == 200:
                    data = response.json()
                    markets = data.get("markets", [])

                    if markets:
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

            except Exception as e:
                print(f"  Error fetching markets for {series_ticker}: {e}")
                continue

            if (i + 1) % 25 == 0:
                print(f"  Processed {i + 1}/100 series...")

        print(f"✓ Total: {len(seen_tickers)} markets, {len(seen_events)} unique events")
        print(f"✓ Total liquidity: ${total_liquidity:,.2f}")

        return {
            "count": len(seen_tickers),
            "liquidity": total_liquidity,
            "events": len(seen_events),
            "breakdown": sport_breakdown
        }

    except Exception as e:
        print(f"❌ Kalshi Exception: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

if __name__ == "__main__":
    # Fetch data from both platforms
    poly_data = fetch_polymarket_data()
    kalshi_data = fetch_kalshi_data()
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    if "error" not in poly_data:
        print(f"\n🔵 POLYMARKET:")
        print(f"  Active Markets: {poly_data['count']:,}")
        print(f"  Total Liquidity: ${poly_data['liquidity']:,.2f}")
        print(f"  Unique Events: {poly_data['events']:,}")
        print(f"\n  Breakdown by Sport:")
        for sport, stats in sorted(poly_data['breakdown'].items(), 
                                   key=lambda x: x[1]['liquidity'], reverse=True):
            print(f"    {sport.upper()}: {stats['count']} markets, ${stats['liquidity']:,.0f}")
    else:
        print(f"\n🔵 POLYMARKET: ❌ {poly_data['error']}")
    
    if "error" not in kalshi_data:
        print(f"\n🟢 KALSHI:")
        print(f"  Active Markets: {kalshi_data['count']:,}")
        print(f"  Total Liquidity: ${kalshi_data['liquidity']:,.2f}")
        print(f"  Unique Events: {kalshi_data['events']:,}")
        print(f"\n  Breakdown by Sport:")
        for sport, stats in sorted(kalshi_data['breakdown'].items(), 
                                   key=lambda x: x[1]['liquidity'], reverse=True):
            print(f"    {sport}: {stats['count']} markets, ${stats['liquidity']:,.0f}")
    else:
        print(f"\n🟢 KALSHI: ❌ {kalshi_data['error']}")
    
    print("\n" + "=" * 60)
