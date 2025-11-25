#!/usr/bin/env python3
"""Diagnostic script to check Polymarket sport categorization"""

import requests
from datetime import datetime, timedelta, timezone
import time

cutoff_date = datetime.now(timezone.utc) + timedelta(days=30)

# Get sports metadata
sports_url = "https://gamma-api.polymarket.com/sports"
sports_response = requests.get(sports_url, timeout=10)
sports_data = sports_response.json()

# Create tag mapping
tag_to_sport = {}
for sport in sports_data:
    sport_name = sport.get('sport', 'unknown')
    tags = sport.get('tags', '')
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        for tag in tag_list:
            tag_to_sport[tag] = sport_name

print(f"Total tags: {len(tag_to_sport)}")

# Test with first 5 tags
sport_breakdown = {}
sorted_tag_ids = sorted(list(tag_to_sport.keys()))

for tag_idx, tag_id in enumerate(sorted_tag_ids[:5]):
    sport_name = tag_to_sport.get(tag_id, 'unknown')
    print(f"\nTag {tag_idx + 1}/5: {sport_name} ({tag_id})")
    
    events_url = "https://gamma-api.polymarket.com/events"
    params = {
        "tag_id": tag_id,
        "limit": 100,
        "offset": 0,
        "closed": "false",
        "active": "true"
    }
    
    response = requests.get(events_url, params=params, timeout=10)
    if response.status_code == 200:
        events = response.json()
        print(f"  Events: {len(events)}")
        
        # Count markets
        market_count = 0
        for event in events:
            markets = event.get('markets', [])
            market_count += len(markets)
        
        print(f"  Markets: {market_count}")
        
        # Track in breakdown
        if sport_name not in sport_breakdown:
            sport_breakdown[sport_name] = {'count': 0, 'events': 0}
        
        sport_breakdown[sport_name]['count'] += market_count
        sport_breakdown[sport_name]['events'] += len(events)

print(f"\n{'='*60}")
print("SPORT BREAKDOWN:")
print(f"{'='*60}")
for sport, stats in sorted(sport_breakdown.items()):
    print(f"{sport}: {stats['count']} markets, {stats['events']} events")
