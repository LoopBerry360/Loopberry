import os
import json
import urllib.request
from datetime import datetime, timezone, timedelta

# ==========================================
# 1. LOOPBERRY SETTINGS (EDIT THESE ANYTIME)
# ==========================================
MOCK_MODE = True  # Set to False once you are ready to spend Apify credits on live Facebook Marketplace scans

SEARCHES = [
    {
        "keyword": "iPhone 14",
        "max_price_aud": 550,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["case", "box only", "broken", "locked", "wanted", "screen"]
    },
    {
        "keyword": "Dyson V11",
        "max_price_aud": 250,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["filter", "battery", "charger", "stand", "parts", "broken"]
    },
    {
        "keyword": "Makita drill",
        "max_price_aud": 140,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["skin only", "bag", "charger", "broken", "wanted"]
    }
]

# Apify Facebook Marketplace Scraper Actor ID
APIFY_ACTOR_ID = "apify~facebook-marketplace-scraper"

# ==========================================
# 2. FETCH DEALS (MOCK OR LIVE APIFY)
# ==========================================
def get_sydney_time():
    syd_tz = timezone(timedelta(hours=11))
    return datetime.now(syd_tz).strftime("%d %b %Y, %I:%M %p AEDT")

def fetch_deals():
    if MOCK_MODE:
        return [
            {
                "id": "mock-1",
                "title": "Apple iPhone 14 128GB Midnight - Great Condition",
                "price": 480,
                "suburb": "Parramatta, NSW",
                "image": "https://unsplash.com",
                "url": "https://facebook.com"
            },
            {
                "id": "mock-2",
                "title": "Dyson V11 Absolute Cordless Vacuum + All Attachments",
                "price": 210,
                "suburb": "Westmead, NSW",
                "image": "https://unsplash.com",
                "url": "https://facebook.com"
            },
            {
                "id": "mock-3",
                "title": "Makita 18V Brushless Hammer Drill + 5Ah Battery",
                "price": 120,
                "suburb": "Merrylands, NSW",
                "image": "https://unsplash.com",
                "url": "https://facebook.com"
            }
        ]

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("No APIFY_TOKEN found; skipping live scan.")
        return []

    found = []
    for rule in SEARCHES:
        try:
            api_url = f"https://apify.com{APIFY_ACTOR_ID}/run-sync-get-dataset-items?token={token}"
            payload = json.dumps({
                "searchQueries": [rule["keyword"]],
                "location": rule["suburb"],
                "maxItems": 10
            }).encode("utf-8")

            req = urllib.request.Request(api_url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                items = json.loads(resp.read().decode("utf-8"))

            for item in items:
                title = str(item.get("title") or item.get("marketplace_listing_title") or "Untitled Item")
                raw_price = str(item.get("price") or item.get("listing_price", {}).get("amount") or "0")
                digits = "".join(c for c in raw_price if c.isdigit())
                price = int(digits) if digits else 0
                link = item.get("url") or item.get("listingUrl") or "https://facebook.com"
                img = item.get("image") or item.get("primary_listing_photo", {}).get("image", {}).get("uri") or "https://unsplash.com"
                loc = item.get("location") or rule["suburb"]

                title_lower = title.lower()
                if any(bad.lower() in title_lower for bad in rule["negative_keywords"]):
                    continue
                if price <= 0 or price > rule["max_price_aud"]:
                    continue

                found.append({
                    "id": link,
                    "title": title,
                    "price": price,
                    "suburb": loc,
                    "image": img,
                    "url": link
                })
        except Exception as e:
            print(f"Error scanning '{rule['keyword']}': {e}")

    return found

# ==========================================
# 3. SAVE DEALS & BUILD LOOPBERRY WEBSITE
# ==========================================
def main():
    try:
        with open("deals.json", "r", encoding="utf-8") as f:
            existing_deals = json.load(f)
            if not isinstance(existing_deals, list):
                existing_deals = []
    except Exception:
        existing_deals = []

    seen_ids = {d.get("id") for d in existing_deals}
    new_deals = fetch_deals()

    for deal in new_deals:
        if deal["id"] not in seen_ids:
            deal["found_at"] = get_sydney_time()
            existing_deals.insert(0, deal)
            seen_ids.add(deal["id"])

    existing_deals = existing_deals[:50]

    with open("deals.json", "w", encoding="utf-8") as f:
        json.dump(existing_deals, f, indent=2)

    cards_html = ""
    for d in existing_deals:
        cards_html += f"""
        <div class="card">
            <img src="{d.get('image', '')}" alt="Item photo" loading="lazy" />
            <div class="card-body">
                <div class="price-row">
                    <span class="price">${d.get('price', 0)} AUD</span>
                    <span class="suburb">📍 {d.get('suburb', 'Sydney, NSW')}</span>
                </div>
                <h3>{d.get('title', 'Deal')}</h3>
                <p class="time">Found: {d.get('found_at', 'Just now')}</p>
                <a href="{d.get('url', '#')}" target="_blank" rel="noopener" class="btn">View on Marketplace →</a>
            </div>
        </div>
        """

    if not cards_html:
        cards_html = '<div class="empty">No deals matched yet — Loopberry is scanning every 15 minutes!</div>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Loopberry — Instant Flip Alerts</title>
    <meta name="theme-color" content="#8E24AA" />
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{ background: #0f0e13; color: #f4f4f6; padding-bottom: 40px; }}
        header {{ background: linear-gradient(135deg, #6a1b9a, #8e24aa); padding: 24px 16px; text-align: center; box-shadow: 0 4px 20px rgba(0,0,0,0.4); }}
        header h1 {{ font-size: 1.8rem; font-weight: 800; letter-spacing: -0.5px; }}
        header p {{ font-size: 0.9rem; opacity: 0.9; margin-top: 6px; }}
        .badge {{ display: inline-block; background: rgba(0,0,0,0.25); padding: 4px 12px; border-radius: 999px; font-size: 0.78rem; margin-top: 10px; }}
        .container {{ max-width: 900px; margin: 20px auto; padding: 0 16px; display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 18px; }}
        .card {{ background: #1a1822; border: 1px solid #2c2838; border-radius: 16px; overflow: hidden; display: flex; flex-direction: column; }}
        .card img {{ width: 100%; height: 190px; object-fit: cover; background: #252230; }}
        .card-body {{ padding: 16px; display: flex; flex-direction: column; flex-grow: 1; }}
        .price-row {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }}
        .price {{ font-size: 1.3rem; font-weight: 800; color: #ce93d8; }}
        .suburb {{ font-size: 0.8rem; color: #a8a3b5; }}
        h3 {{ font-size: 1rem; line-height: 1.35; margin-bottom: 8px; flex-grow: 1; }}
        .time {{ font-size: 0.75rem; color: #7e788c; margin-bottom: 14px; }}
        .btn {{ display: block; text-align: center; background: #8e24aa; color: #fff; text-decoration: none; font-weight: 700; padding: 12px; border-radius: 10px; transition: background 0.2s; }}
        .btn:hover {{ background: #ab47bc; }}
        .empty {{ grid-column: 1 / -1; text-align: center; padding: 50px 20px; color: #a8a3b5; background: #1a1822; border-radius: 16px; }}
    </style>
</head>
<body>
    <header>
        <h1>🫐 Loopberry</h1>
        <p>Automated Reseller Deal Radar • Western Sydney</p>
        <div class="badge">Last scan: {get_sydney_time()}</div>
    </header>
    <main class="container">
        {cards_html}
    </main>
</body>
</html>
"""

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)

    print("Successfully updated deals.json and index.html!")

if __name__ == "__main__":
    main()

