import os
import time
import base64
import json
import datetime as dt
from typing import Dict, Any

from flask import Flask, jsonify, send_from_directory
import requests
from dotenv import load_dotenv
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives import serialization

load_dotenv()

app = Flask(__name__, static_folder='public')

BASE_URL = os.getenv("KALSHI_BASE_URL", "https://api.elections.kalshi.com/trade-api/v2")
API_KEY_ID = os.getenv("KALSHI_API_KEY_ID")
PRIVATE_KEY_PEM = os.getenv("KALSHI_PRIVATE_KEY")

# Load Private Key
private_key = None
if PRIVATE_KEY_PEM:
    try:
        # Check if it's a file path
        if os.path.exists(PRIVATE_KEY_PEM) and os.path.isfile(PRIVATE_KEY_PEM):
            with open(PRIVATE_KEY_PEM, "rb") as key_file:
                private_key = serialization.load_pem_private_key(
                    key_file.read(),
                    password=None
                )
        else:
            # Assume it's the PEM string directly
            # Replace literal \n with actual newlines
            pem_data = PRIVATE_KEY_PEM.replace('\\n', '\n').encode('utf-8')
            private_key = serialization.load_pem_private_key(
                pem_data,
                password=None
            )
        print("✅ Private key loaded successfully")
    except Exception as e:
        print(f"❌ Error loading private key: {e}")

def sign_request(method: str, path: str, timestamp: str) -> str:
    if not private_key:
        return ""
    
    # Message = timestamp + method + path
    # Path should not include query parameters
    msg_string = f"{timestamp}{method}{path}"
    message = msg_string.encode('utf-8')

    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode('utf-8')

def get_kalshi_headers(method: str, path: str) -> Dict[str, str]:
    if not API_KEY_ID or not private_key:
        print("Missing Kalshi credentials for signing.")
        return {}

    timestamp = str(int(time.time() * 1000))
    signature = sign_request(method, path, timestamp)

    return {
        "KALSHI-ACCESS-KEY": API_KEY_ID,
        "KALSHI-ACCESS-SIGNATURE": signature,
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
        "Content-Type": "application/json",
    }

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

@app.route('/script.js')
def script():
    return send_from_directory('public', 'script.js')

@app.route('/api/kalshi')
def get_kalshi_markets():
    try:
        # Kalshi provides public unauthenticated endpoints!
        # No authentication needed for market data
        url = f"{BASE_URL}/markets"
        params = {"limit": 100, "status": "open"}
        
        print(f"Fetching Kalshi (public): {url}")
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            print(f"Kalshi Error: {response.status_code} - {response.text}")
            return jsonify({"error": f"Kalshi API returned {response.status_code}", "details": response.text}), response.status_code

        data = response.json()
        markets = data.get("markets", [])
        
        # Filter for sports
        sports_markets = [
            m for m in markets 
            if m.get('category') in ['Sports', 'MLB', 'NBA', 'NFL', 'NHL', 'Soccer']
        ]

        liquidity = sum(m.get('liquidity', 0) for m in sports_markets)

        return jsonify({
            "count": len(sports_markets),
            "liquidity": liquidity,
            "markets": [{
                "id": m.get('ticker'),
                "event": m.get('event_ticker'),
                "question": m.get('title'),
                "liquidity": m.get('liquidity')
            } for m in sports_markets]
        })

    except Exception as e:
        print(f"Kalshi Exception: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/polymarket')
def get_polymarket_markets():
    try:
        print("Fetching Polymarket sports metadata...")
        # Step 1: Get sports metadata with tag IDs
        sports_url = "https://gamma-api.polymarket.com/sports"
        sports_response = requests.get(sports_url)
        
        if sports_response.status_code != 200:
            return jsonify({"error": f"Polymarket sports API returned {sports_response.status_code}"}), sports_response.status_code

        sports_data = sports_response.json()
        
        # Create a mapping of tag_id -> sport name for breakdown
        tag_to_sport = {}
        for sport in sports_data:
            sport_name = sport.get('sport', 'unknown')
            tags = sport.get('tags', '')
            if tags:
                tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
                for tag in tag_list:
                    tag_to_sport[tag] = sport_name
        
        # Step 2: Extract all tag IDs from sports
        all_tag_ids = set(tag_to_sport.keys())
        print(f"Found {len(all_tag_ids)} unique sports tag IDs")
        
        # Calculate 24 hours from now
        now = dt.datetime.now(dt.timezone.utc)
        twenty_four_hours_later = now + dt.timedelta(hours=24)
        
        # Step 3: Fetch events for each tag ID
        total_liquidity = 0
        market_count = 0
        all_sports_events = []
        seen_event_ids = set()
        sport_breakdown = {}  # sport_name -> {count, liquidity, events}
        
        # Query events using tag IDs (limit to avoid too many requests)
        for tag_id in list(all_tag_ids)[:20]:  # Limit to first 20 tags to avoid rate limits
            events_url = "https://gamma-api.polymarket.com/events"
            params = {
                "tag_id": tag_id,
                "limit": 50,
                "closed": "false",
                "active": "true"
            }
            
            events_response = requests.get(events_url, params=params)
            if events_response.status_code == 200:
                events = events_response.json()
                sport_name = tag_to_sport.get(tag_id, 'unknown')
                
                for event in events:
                    event_id = event.get('id')
                    
                    # Filter by end date - only events closing in next 24 hours
                    end_date_str = event.get('endDate')
                    if end_date_str:
                        try:
                            # Parse ISO format: "2025-12-10T12:00:00Z"
                            end_date = dt.datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
                            
                            # Skip if event closes after 24 hours
                            if end_date > twenty_four_hours_later:
                                continue
                                
                        except Exception as e:
                            print(f"Error parsing date {end_date_str}: {e}")
                            continue
                    
                    if event_id not in seen_event_ids:
                        seen_event_ids.add(event_id)
                        all_sports_events.append(event)
                        
                        # Initialize sport breakdown if needed
                        if sport_name not in sport_breakdown:
                            sport_breakdown[sport_name] = {
                                'count': 0,
                                'liquidity': 0,
                                'events': 0
                            }
                        
                        sport_breakdown[sport_name]['events'] += 1
                        
                        for market in event.get('markets', []):
                            market_liquidity = float(market.get('liquidity', 0) or 0)
                            market_count += 1
                            total_liquidity += market_liquidity
                            
                            sport_breakdown[sport_name]['count'] += 1
                            sport_breakdown[sport_name]['liquidity'] += market_liquidity
        
        print(f"Found {len(all_sports_events)} events closing in next 24h, {market_count} markets")
        
        # Sort breakdown by market count (descending)
        sorted_breakdown = dict(sorted(
            sport_breakdown.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        ))
        
        return jsonify({
            "count": market_count,
            "liquidity": total_liquidity,
            "events": len(all_sports_events),
            "breakdown": sorted_breakdown
        })

    except Exception as e:
        print(f"Polymarket Exception: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    print(f"Starting Flask server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)
