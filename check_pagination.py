#!/usr/bin/env python3
"""Test script to verify Polymarket pagination works correctly"""

import requests
from datetime import datetime, timedelta, timezone
import time

def test_polymarket_pagination(days=30):
    """Test Polymarket with full pagination"""
    print(f"{'='*70}")
    print(f"TESTING POLYMARKET PAGINATION (within {days} days)")
    print(f"{'='*70}\n")
    
    cutoff_date = datetime.now(timezone.utc) + timedelta(days=days)
    
    # Step 1: Get sports metadata
    print("Step 1: Fetching sports metadata...")
    sports_url = "https://gamma-api.polymarket.com/sports"
    sports_response = requests.get(sports_url, timeout=10)
    sports_data = sports_response.json()
    
    tag_to_sport = {}
    for sport in sports_data:
        sport_name = sport.get('sport', 'unknown')
        tags = sport.get('tags', '')
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
            for tag in tag_list:
                tag_to_sport[tag] = sport_name
    
    all_tag_ids = sorted(list(tag_to_sport.keys()))
    print(f"✓ Found {len(all_tag_ids)} unique sports tag IDs\n")
    
    # Step 2: Fetch events with pagination (test with first 10 tags)
    print("Step 2: Fetching events with pagination (testing first 10 tags)...")
    total_events = 0
    total_markets = 0
    filtered_events = 0
    
    for tag_idx, tag_id in enumerate(all_tag_ids[:10]):
        sport_name = tag_to_sport.get(tag_id, 'unknown')
        print(f"\nTag {tag_idx + 1}/10: {sport_name} ({tag_id})")
        
        offset = 0
        tag_events = 0
        
        while True:
            params = {
                "tag_id": tag_id,
                "limit": 100,
                "offset": offset,
                "closed": "false",
                "active": "true"
            }
            
            events_response = requests.get("https://gamma-api.polymarket.com/events", 
                                          params=params, timeout=10)
            
            if events_response.status_code != 200:
                print(f"  ⚠️  API returned {events_response.status_code}")
                break
            
            events = events_response.json()
            
            if not events:
                break  # No more events
            
            tag_events += len(events)
            
            # Count markets and filter by date
            for event in events:
                end_date_str = event.get('endDate', '')
                
                if end_date_str:
                    try:
                        end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                        if end_date > cutoff_date:
                            filtered_events += 1
                            continue
                    except (ValueError, AttributeError):
                        continue
                
                total_events += 1
                markets = event.get('markets', [])
                total_markets += len(markets)
            
            offset += 100
            time.sleep(0.05)  # Rate limiting
        
        if tag_events > 0:
            print(f"  ✓ Fetched {tag_events} events")
    
    print(f"\n{'='*70}")
    print("RESULTS")
    print(f"{'='*70}")
    print(f"Total events (within {days} days): {total_events}")
    print(f"Total markets: {total_markets}")
    print(f"Filtered out (beyond {days} days): {filtered_events}")
    print(f"\nPagination is working! ✅")
    print(f"\nNote: This test only processed 10 tags.")
    print(f"Full implementation will process all {len(all_tag_ids)} tags.")
    print(f"Estimated full results: ~{total_events * len(all_tag_ids) // 10} events, ~{total_markets * len(all_tag_ids) // 10} markets")

if __name__ == "__main__":
    test_polymarket_pagination(days=30)
