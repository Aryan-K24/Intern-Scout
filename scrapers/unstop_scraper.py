import requests
import urllib.parse
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json"
}

def scout_unstop(keywords=None, limit_per_keyword=8):
    if keywords is None:
        keywords = ["frontend", "full stack", "software developer", "ai ml", "web developer"]
    
    results = []
    seen_ids = set()

    for kw in keywords:
        try:
            url = f"https://unstop.com/api/public/opportunity/search-result?opportunity=internships&searchTerm={urllib.parse.quote(kw)}&per_page={limit_per_keyword}"
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            
            data = resp.json().get("data", {}).get("data", [])
            for item in data:
                opp_id = item.get("id")
                if not opp_id or opp_id in seen_ids:
                    continue
                seen_ids.add(opp_id)

                title = item.get("title", "")
                org = item.get("organisation", {}).get("name", "Leading Startup")
                job_detail = item.get("job_detail", {}) or {}
                
                # Check locations
                raw_locs = job_detail.get("locations") or []
                loc_names = [l.get("name", "") for l in raw_locs if isinstance(l, dict) and l.get("name")]
                location_str = ", ".join(loc_names) if loc_names else "Remote / Flexible"
                is_remote = "remote" in location_str.lower() or not loc_names

                # Check stipend
                sal_min = job_detail.get("salary_min")
                sal_max = job_detail.get("salary_max")
                if sal_min and sal_max:
                    stipend = f"₹{sal_min:,} - ₹{sal_max:,} / month"
                elif sal_min:
                    stipend = f"₹{sal_min:,}+ / month"
                else:
                    stipend = "Competitive Paid Stipend"

                public_url = item.get("public_url")
                if public_url:
                    apply_url = f"https://unstop.com/{public_url}" if not public_url.startswith("http") else public_url
                else:
                    apply_url = f"https://unstop.com/o/{opp_id}"

                results.append({
                    "title": title,
                    "company": org,
                    "location": location_str,
                    "region": "India",
                    "is_remote": is_remote,
                    "stipend": stipend,
                    "source": "Unstop",
                    "url": apply_url,
                    "description": f"Internship posted on Unstop by {org} for {title}. Locations: {location_str}."
                })
        except Exception as e:
            print(f"[Unstop] Error for keyword {kw}: {e}")

    return results

if __name__ == "__main__":
    jobs = scout_unstop()
    print(f"Scouted {len(jobs)} jobs from Unstop")
    for j in jobs[:3]:
        print(j)
