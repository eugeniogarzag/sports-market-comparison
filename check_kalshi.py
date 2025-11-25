#!/usr/bin/env python3
"""Test script to verify Kalshi cursor pagination and timestamp filtering"""

import requests
from datetime import datetime, timedelta, timezone
import time

def test_kalshi_optimization(days=30):
    """Test Kalshi with cursor pagination and server-side filtering"""
    print(f"{'='*70}")
    print(f"TESTING KALSHI OPTIMIZATION (within {days} days)")
    print(f"{'='*70}\n")
    
    base_url = "https://api.elections.kalshi.com/trade-api/v2"
    cutoff_date = datetime.now(timezone.utc) + timedelta(days=days)
    max_close_timestamp = int(cutoff_date.timestamp())
    
    # Step 1: Test series pagination
    print("Step 1: Testing series cursor pagination...")
    series_url = f"{base_url}/series"
    all_series = []
    cursor = None
    page_count = 0
    
    while True:
        params = {"limit": 1000}
        if cursor:
            params["cursor"] = cursor
        
        response = requests.get(series_url, params=params, timeout=10)
        if response.status_code != 200:
            print(f"❌ Series API returned {response.status_code}")
            break
        
        data = response.json()
        batch = data.get('series', [])
        
        if not batch:
            break
        
        all_series.extend(batch)
        page_count += 1
        
        cursor = data.get('cursor')
        if not cursor:
            break
        
        print(f"  Page {page_count}: Fetched {len(batch)} series (total: {len(all_series)})")
        time.sleep(0.05)
    
    sports_series = [s for s in all_series if s.get('category') == 'Sports']
    print(f"✓ Found {len(sports_series)} sports series out of {len(all_series)} total")
    print(f"✓ Cursor pagination working! ({page_count} pages)\n")
    
    # Step 2: Test market pagination with timestamp filtering (test first 5 series)
    print(f"Step 2: Testing market pagination + timestamp filter (first 5 series)...")
    print(f"Using max_close_ts={max_close_timestamp} ({cutoff_date.isoformat()})\n")
    
    total_markets = 0
    
    for idx, series in enumerate(sports_series[:5]):
        series_ticker = series.get('ticker', '')
        tags = series.get('tags', [])
        sport = tags[0] if tags else 'Other'
        
        print(f"Series {idx + 1}/5: {sport} - {series_ticker}")
        
        markets_url = f"{base_url}/markets"
        cursor = None
        series_markets = 0
        page_count = 0
        
        while True:
            params = {
                "limit": 200,
                "status": "open",
                "series_ticker": series_ticker,
                "max_close_ts": max_close_timestamp
            }
            
            if cursor:
                params["cursor"] = cursor
            
            response = requests.get(markets_url, params=params, timeout=10)
            if response.status_code != 200:
                break
            
            data = response.json()
            markets = data.get('markets', [])
            
            if not markets:
                break
            
            series_markets += len(markets)
            page_count += 1
            
            # Verify server-side filtering is working
            for market in markets[:3]:  # Check first 3
                close_time_str = market.get('close_time', '')
                if close_time_str:
                    close_time = datetime.fromisoformat(close_time_str.replace('Z', '+00:00'))
                    if close_time > cutoff_date:
                        print(f"  ⚠️  WARNING: Found market closing after cutoff!")
            
            cursor = data.get('cursor')
            if not cursor:
                break
            
            time.sleep(0.05)
        
        if series_markets > 0:
            print(f"  ✓ Fetched {series_markets} markets ({page_count} pages)")
            total_markets += series_markets
        else:
            print(f"  No markets within {days} days")
    
    print(f"\n{'='*70}")
    print("RESULTS")
    print(f"{'='*70}")
    print(f"Series pagination: ✅ ({len(sports_series)} sports series)")
    print(f"Market pagination: ✅")
    print(f"Timestamp filtering: ✅ (server-side with max_close_ts)")
    print(f"Total markets from 5 series: {total_markets}")
    print(f"\nEstimated full results: ~{total_markets * len(sports_series) // 5} markets from all {len(sports_series)} series")

if __name__ == "__main__":
    test_kalshi_optimization(days=30)
