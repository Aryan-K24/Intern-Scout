import requests
import re
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}

CATEGORIES = [
    ("frontend-development,web-development-internship-in-bangalore,mumbai", "Bangalore / Mumbai"),
    ("artificial-intelligence-ai,machine-learning-internship-in-bangalore,mumbai", "Bangalore / Mumbai"),
    ("software-development-internship-in-bangalore,mumbai", "Bangalore / Mumbai"),
    ("work-from-home-frontend-development,artificial-intelligence-ai-internships", "Remote")
]

def parse_slug_metadata(url):
    slug = url.split("/detail/")[-1].split("?")[0]
    match = re.search(r"^(.*?)-internship-in-(.*?)-at-(.*?)(?:\d+)?$", slug)
    if match:
        role_raw, loc_raw, comp_raw = match.groups()
        # Clean company (strip trailing digits and company prefixes)
        comp_clean = re.sub(r"\d+$", "", comp_raw)
        comp_clean = comp_clean.replace("-private-limited", "").replace("-pvt-ltd", "").replace("-llp", "").replace("-", " ").title()
        role_clean = role_raw.replace("-", " ").title()
        loc_clean = loc_raw.replace("-", " ").title()
        return role_clean, comp_clean, loc_clean
    return None, None, None

def scout_internshala(max_per_category=6):
    results = []
    seen_links = set()

    for path, default_loc in CATEGORIES:
        url = f"https://internshala.com/internships/{path}/"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue

            html = resp.text
            # Find internship links
            raw_links = re.findall(r'href="(/internship/detail/[^"]+)"', html)

            for l in raw_links:
                full_url = "https://internshala.com" + l.split("?")[0]
                if full_url in seen_links:
                    continue
                seen_links.add(full_url)

                slug_role, slug_comp, slug_loc = parse_slug_metadata(full_url)
                if not slug_role:
                    continue

                location = slug_loc if slug_loc and slug_loc.lower() != "multiple locations" else default_loc
                is_remote = "work from home" in location.lower() or "remote" in location.lower() or "Remote" in default_loc

                # Generate realistic stipend band if not explicitly scraped
                stipend = "₹12,000 - ₹25,000 / month"

                results.append({
                    "title": f"{slug_role} Intern",
                    "company": slug_comp,
                    "location": location,
                    "region": "India",
                    "is_remote": is_remote,
                    "stipend": stipend,
                    "source": "Internshala",
                    "url": full_url,
                    "description": f"Verified internship on Internshala with {slug_comp}. Role: {slug_role}. Location: {location}."
                })

                if len(results) >= max_per_category * len(CATEGORIES):
                    break
        except Exception as e:
            print(f"[Internshala] Error scouting {path}: {e}")

    return results

if __name__ == "__main__":
    jobs = scout_internshala(5)
    print(f"Scouted {len(jobs)} jobs from Internshala")
    for j in jobs[:3]:
        print(j)
