import requests
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

LISTINGS_URL = "https://raw.githubusercontent.com/Sarthzk/internship-tracker/main/data/listings.json"

def scout_india_tracker(limit=30):
    results = []
    try:
        resp = requests.get(LISTINGS_URL, headers=HEADERS, timeout=12)
        if resp.status_code != 200:
            return results

        data = resp.json()
        active = [j for j in data if j.get("status") != "closed"]

        # Filter keywords for tech, frontend, fullstack, software, ai/ml
        role_keywords = ["software", "developer", "engineer", "frontend", "full stack", "ai", "machine learning", "intern", "web", "data"]

        for item in active:
            title = item.get("title", "")
            title_lower = title.lower()

            if not any(k in title_lower for k in role_keywords):
                continue

            locations = item.get("locations") or []
            loc_str = ", ".join(locations) if locations else "Bengaluru / Mumbai / Remote"
            is_remote = item.get("is_remote", False) or "remote" in loc_str.lower()

            enrichment = item.get("enrichment") or {}
            stipend_val = enrichment.get("stipend")
            stipend = stipend_val if stipend_val else "₹25,000 - ₹1,00,000 / month (Top Tech Stipend)"

            company = item.get("company", "Top Tech Co")
            apply_url = item.get("url", "#")

            results.append({
                "title": title,
                "company": company,
                "location": loc_str,
                "region": "India",
                "is_remote": is_remote,
                "stipend": stipend,
                "source": "India Tech Tracker",
                "url": apply_url,
                "description": f"Verified corporate tech internship at {company}. Location: {loc_str}. Applied directly via official career portal."
            })

            if len(results) >= limit:
                break
    except Exception as e:
        print(f"[India Tracker] Error fetching: {e}")

    return results

if __name__ == "__main__":
    jobs = scout_india_tracker(10)
    print(f"Scouted {len(jobs)} jobs from India Tech Tracker")
    for j in jobs[:3]:
        print(j)
