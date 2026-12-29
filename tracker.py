import os
import json
import urllib.request
from datetime import datetime, timezone, timedelta

# ==========================================
# 1. LOOPBERRY SETTINGS (EDIT THESE ANYTIME)
# ==========================================
MOCK_MODE = True  # Set to False when ready for live Facebook Marketplace scans

SEARCHES = [
    {
        "keyword": "iPhone 14",
        "max_price_aud": 550,
        "est_resell_aud": 720,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["case", "box only", "broken", "locked", "wanted", "screen"]
    },
    {
        "keyword": "Dyson V11",
        "max_price_aud": 250,
        "est_resell_aud": 380,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["filter", "battery", "charger", "stand", "parts", "broken"]
    },
    {
        "keyword": "Makita drill",
        "max_price_aud": 140,
        "est_resell_aud": 220,
        "suburb": "Parramatta NSW",
        "negative_keywords": ["skin only", "bag", "charger", "broken", "wanted"]
    }
]

APIFY_ACTOR_ID = "apify~facebook-marketplace-scraper"

# ==========================================
# 2. FETCH DEALS
# ==========================================
def get_sydney_time():
    syd_tz = timezone(timedelta(hours=11))
    return datetime.now(syd_tz).strftime("%d %b, %I:%M %p")

def fetch_deals():
    if MOCK_MODE:
        return [
            {
                "id": "mock-v2-1",
                "title": "Apple iPhone 14 128GB Midnight - Great Condition",
                "price": 480,
                "est_profit": 240,
                "suburb": "Parramatta, NSW",
                "image": "https://pexels.com",
                "url": "https://facebook.com"
            },
            {
                "id": "mock-v2-2",
                "title": "Dyson V11 Absolute Cordless Vacuum + All Attachments",
                "price": 210,
                "est_profit": 170,
                "suburb": "Westmead, NSW",
                "image": "https://pexels.com",
                "url": "https://facebook.com"
            },
            {
                "id": "mock-v2-3",
                "title": "Makita 18V Brushless Hammer Drill + 5Ah Battery",
                "price": 120,
                "est_profit": 100,
                "suburb": "Merrylands, NSW",
                "image": "https://pexels.com",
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
                img = item.get("image") or item.get("primary_listing_photo", {}).get("image", {}).get("uri") or ""
                loc = item.get("location") or rule["suburb"]

                title_lower = title.lower()
                if any(bad.lower() in title_lower for bad in rule["negative_keywords"]):
                    continue
                if price <= 0 or price > rule["max_price_aud"]:
                    continue

                est_profit = max(0, rule.get("est_resell_aud", price) - price)
                found.append({
                    "id": link,
                    "title": title,
                    "price": price,
                    "est_profit": est_profit,
                    "suburb": loc,
                    "image": img,
                    "url": link
                })
        except Exception as e:
            print(f"Error scanning '{rule['keyword']}': {e}")

    return found

# ==========================================
# 3. SAVE DEALS & BUILD LIGHT PURPLE + ORANGE UI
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
        profit = d.get("est_profit", 0)
        profit_badge = f'<span class="profit-pill">+${profit} est. profit</span>' if profit > 0 else ""
        img_url = d.get("image", "")
        cards_html += f"""
        <div class="card" data-title="{d.get('title', '').lower()}">
            <div class="img-wrap">
                <img src="{img_url}" alt="{d.get('title', 'Deal')}" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';" />
                <div class="img-fallback" style="display:none;">🫐</div>
                {profit_badge}
            </div>
            <div class="card-body">
                <div class="meta">
                    <span class="suburb">📍 {d.get('suburb', 'Sydney, NSW')}</span>
                    <span class="time">{d.get('found_at', 'Just now')}</span>
                </div>
                <h3>{d.get('title', 'Deal')}</h3>
                <div class="bottom-row">
                    <div class="price">${d.get('price', 0)} <span>AUD</span></div>
                    <a href="{d.get('url', '#')}" target="_blank" rel="noopener" class="btn">Snag Deal →</a>
                </div>
            </div>
        </div>
        """

    if not cards_html:
        cards_html = '<div class="empty">No deals matched yet — Loopberry is scanning Western Sydney!</div>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Loopberry — Instant Flip Radar</title>
    <meta name="theme-color" content="#F5F0FF" />
    <style>
        :root {{
            --bg-lavender: #F6F2FF;
            --card-white: #FFFFFF;
            --purple-deep: #3B1E6D;
            --purple-soft: #EDE4FF;
            --purple-border: #E2D6FA;
            --orange: #FF6B2C;
            --orange-hover: #E85A1C;
            --orange-soft: #FFF0E8;
            --text-muted: #6E6287;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{ background: var(--bg-lavender); color: var(--purple-deep); padding-bottom: 50px; }}
        
        nav {{
            background: rgba(255, 255, 255, 0.85);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--purple-border);
            position: sticky;
            top: 0;
            z-index: 10;
            padding: 14px 20px;
        }}
        .nav-inner {{
            max-width: 980px;
            margin: 0 auto;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .brand {{ display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.35rem; color: var(--purple-deep); }}
        .logo-dot {{
            width: 34px; height: 34px; border-radius: 10px;
            background: linear-gradient(135deg, #9D7BFF, var(--orange));
            display: flex; align-items: center; justify-content: center;
            color: white; font-size: 1.1rem;
        }}
        .scan-pill {{
            background: var(--purple-soft);
            color: var(--purple-deep);
            font-size: 0.78rem;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 999px;
        }}

        .hero {{
            max-width: 980px;
            margin: 26px auto 18px;
            padding: 0 20px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 16px;
            flex-wrap: wrap;
        }}
        .hero h1 {{ font-size: 1.75rem; font-weight: 800; letter-spacing: -0.5px; }}
        .hero p {{ color: var(--text-muted); font-size: 0.95rem; margin-top: 4px; }}
        .search-box {{
            background: var(--card-white);
            border: 1.5px solid var(--purple-border);
            border-radius: 12px;
            padding: 10px 14px;
            font-size: 0.9rem;
            color: var(--purple-deep);
            width: 260px;
            outline: none;
        }}
        .search-box:focus {{ border-color: var(--orange); }}

        .grid {{
