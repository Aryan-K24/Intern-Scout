import requests
import re
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# Curated High-Yield Global Programs (University Fellowships + Southeast Asia + Regional Tech)
GLOBAL_PRESTIGE_PROGRAMS = [
    # --- SWITZERLAND & EUROPE UNIVERSITY FELLOWSHIPS ---
    {
        "title": "Summer Research Fellowship in Computer Science & AI",
        "company": "ETH Zurich",
        "location": "Zurich, Switzerland",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "CHF 4,000 (~$4,500) + Free Housing + Travel Refund",
        "source": "ETH Zurich Careers",
        "url": "https://inf.ethz.ch/studies/summer-research-fellowship.html",
        "description": "Prestigious 2-month summer fellowship for international undergraduate & master students in CS, AI, and systems. Provides full living allowance, campus accommodation, and travel visa support."
    },
    {
        "title": "Summer@EPFL International Fellowship (Computer & AI)",
        "company": "EPFL (École Polytechnique Fédérale de Lausanne)",
        "location": "Lausanne, Switzerland",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "CHF 1,800/month (~$2,000/mo) + Housing + Travel",
        "source": "EPFL Careers",
        "url": "https://www.epfl.ch/education/studies/en/summer-at-epfl/",
        "description": "3-month international summer fellowship hosted by EPFL. Includes paid monthly stipend, subsidized housing reservation, and travel reimbursement with Swiss student visa."
    },
    {
        "title": "AScI Summer Research Programme in AI & Computing",
        "company": "Aalto University",
        "location": "Espoo / Helsinki, Finland",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "€2,000 - €2,400/month + Full Visa Assistance",
        "source": "Aalto University",
        "url": "https://www.aalto.fi/en/aalto-science-institute-asci/asci-internship-programme",
        "description": "12-week paid research internship at Aalto Science Institute in Finland. Full-time employment contract, monthly salary, and comprehensive Schengen visa support for international undergrads."
    },
    {
        "title": "Global Summer Student Fellowship (Software & Computing)",
        "company": "CERN",
        "location": "Geneva, Switzerland",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "90 CHF/day (~$3,000/mo) + Travel Allowance",
        "source": "CERN Careers",
        "url": "https://careers.cern/summer",
        "description": "8-13 week paid internship in Switzerland working on large-scale distributed computing, AI data pipelines, and web platforms with full Swiss visa support."
    },
    {
        "title": "Computer Science Summer Research Internship (MPI-SWS)",
        "company": "Max Planck Institute for Software Systems",
        "location": "Kaiserslautern / Saarbrücken, Germany",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "€1,200/mo + Free Housing + Travel Costs",
        "source": "Max Planck Institute",
        "url": "https://www.mpi-sws.org/internships/",
        "description": "10-12 week paid research internship in Germany for international CS & AI students. Covers complete travel costs, student accommodation, and a monthly stipend."
    },

    # --- JAPAN, SINGAPORE & TAIWAN (ASIA) ---
    {
        "title": "OIST Research Internship (AI & Software Systems)",
        "company": "Okinawa Institute of Science and Technology (OIST)",
        "location": "Okinawa, Japan",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "2,400 JPY/day + Free Housing + Visa + Airfare",
        "source": "Japan Global Internships",
        "url": "https://admissions.oist.jp/oist-research-internship-program",
        "description": "Paid on-site 2-6 month internship in Japan for international undergrads. OIST covers full visa assistance, round-trip flight tickets, furnished campus apartment, and daily living allowance."
    },
    {
        "title": "SIPGA Pre-Graduate AI Research Internship",
        "company": "A*STAR (Agency for Science, Technology and Research)",
        "location": "Singapore",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "SGD 2,000 - 2,500 / month + Visa",
        "source": "A*STAR Singapore",
        "url": "https://www.a-star.edu.sg/scholarships/for-undergraduate-studies/singapore-international-pre-graduate-award-sipga",
        "description": "2-6 month paid attachment in Singapore for top international undergrads. Provides Singapore training employment pass/visa and competitive monthly stipend."
    },
    {
        "title": "Deep Tech & AI Student Internship Program",
        "company": "SGInnovate Singapore",
        "location": "Singapore",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "SGD 1,500 - 2,500 / month",
        "source": "SGInnovate",
        "url": "https://www.sginnovate.com/talent/summart",
        "description": "Connecting international university students with Singapore's premier AI, software engineering, and robotics startups with Work Holiday Pass (WHP) visa sponsorship."
    },
    {
        "title": "Taiwan International Internship Program (TIGP-IIP)",
        "company": "Academia Sinica",
        "location": "Taipei, Taiwan",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "NT$30,000/mo (~$1,000/mo) + Subsidized Housing + Visa",
        "source": "Academia Sinica",
        "url": "https://tigpsip.apps.sinica.edu.tw/index.php",
        "description": "2-3 month fully funded summer internship in Taipei in Artificial Intelligence, Software, and Bioinformatics. Monthly tax-free stipend and visa sponsorship."
    },

    # --- MIDDLE EAST ---
    {
        "title": "Visiting Student Research Internship (AI/Computer Science)",
        "company": "KAUST (King Abdullah University of Science and Technology)",
        "location": "Thuwal, Saudi Arabia",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "$1,000/mo + Free Housing + Full Visa + Airfare",
        "source": "Global Fellows",
        "url": "https://vsrp.kaust.edu.sa/internship-overview",
        "description": "Fully funded 3-6 month on-site internship in AI/ML, Computer Science, and Software Systems. Round-trip flights, full visa, private housing, and $1,000/month living stipend."
    },

    # --- NORTH AMERICA (CANADA & USA) ---
    {
        "title": "Mitacs Globalink Research Internship",
        "company": "Mitacs Canada",
        "location": "Vancouver / Toronto / Montreal, Canada",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "CAD $12,000 Total Funding (Flights, Housing, Visa & Stipend)",
        "source": "Mitacs Canada",
        "url": "https://www.mitacs.ca/our-programs/globalink-research-internship-students/",
        "description": "12-week elite paid research internship across Canadian universities for international students in AI, software engineering, and tech. Fully funded."
    },

    # --- SOUTHEAST ASIA & REGIONAL TECH COMPANIES ---
    {
        "title": "Software & AI Engineering Intern",
        "company": "FPT Software",
        "location": "Hanoi / Ho Chi Minh City, Vietnam (or Remote)",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "$500 - $1,200 / month + Relocation Support",
        "source": "FPT Careers",
        "url": "https://fptsoftware.com/careers",
        "description": "Vietnam's largest global technology company with 30,000+ engineers. Hiring interns for frontend, fullstack, and Generative AI application development."
    },
    {
        "title": "AI & Full Stack Engineer Intern",
        "company": "AMAST AI",
        "location": "Kuala Lumpur, Malaysia (or Remote)",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "MYR 2,000 - 3,500 / month",
        "source": "AMAST Direct",
        "url": "mailto:careers@amast.ai?subject=Application%20for%20AI%20Engineering%20Internship%20-%20Aryan%20Kulkarni",
        "description": "Applied AI company based in Malaysia. Direct application via recruiter email (careers@amast.ai) for software and AI engineering internships."
    },
    {
        "title": "Software Development Intern",
        "company": "Lenovo",
        "location": "Subang Jaya, Malaysia",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "MYR 1,500 - 2,500 / month",
        "source": "Lenovo Careers",
        "url": "https://jobs.lenovo.com/",
        "description": "Global Fortune 500 tech leader hiring technology and software interns for their Southeast Asia operations hub."
    },
    {
        "title": "IT & Software Engineering Intern",
        "company": "Tokio Marine Life Insurance",
        "location": "Kuala Lumpur, Malaysia",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "MYR 1,500 - 2,200 / month",
        "source": "Tokio Marine Careers",
        "url": "https://www.tokiomarine.com/my/en/about-us/careers.html",
        "description": "Fintech & digital insurance software engineering and data analytics internship in Malaysia."
    },
    {
        "title": "Software Engineering & AI Intern",
        "company": "Tessellation Labs",
        "location": "Colombo, Sri Lanka (or Remote)",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "Competitive USD / LKR Stipend",
        "source": "Tessellation Direct",
        "url": "mailto:careers@tessellationlabs.co?subject=Application%20for%20Software%20Internship%20-%20Aryan%20Kulkarni",
        "description": "Software lab building intelligent products. Direct application via recruiter email (careers@tessellationlabs.co)."
    },
    {
        "title": "Software Engineering Intern",
        "company": "Sysco LABS",
        "location": "Colombo, Sri Lanka",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "Competitive Regional Stipend",
        "source": "Sysco LABS Careers",
        "url": "https://syscolabs.lk/careers",
        "description": "Innovation wing of Fortune 50 Sysco, powering large-scale global enterprise and e-commerce tech."
    },
    {
        "title": "Full Stack Developer Intern",
        "company": "Aventude",
        "location": "Colombo, Sri Lanka (or Remote)",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "Competitive Stipend",
        "source": "Aventude Careers",
        "url": "https://aventude.com/careers",
        "description": "Software engineering consultancy working with international enterprise clients."
    },
    {
        "title": "Junior Software / AI Developer Intern",
        "company": "Bosch Global",
        "location": "Stuttgart, Germany / Asia Hubs",
        "region": "Abroad",
        "is_remote": False,
        "stipend": "€1,200 - €1,800 / month",
        "source": "Bosch Careers",
        "url": "https://www.bosch.com/careers/",
        "description": "Global engineering and IoT conglomerate hiring software, computer vision, and AI interns worldwide."
    },

    # --- GLOBAL REMOTE & OPEN SOURCE ---
    {
        "title": "Software Engineering & Open Source Fellowship",
        "company": "MLH (Major League Hacking) Fellowship",
        "location": "Worldwide (Remote)",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "$1,000 - $3,000 Educational Stipend",
        "source": "MLH",
        "url": "https://fellowship.mlh.io/",
        "description": "12-week intensive remote internship paired with top global tech companies. Build open-source software, collaborate with international mentors."
    },
    {
        "title": "Software Engineering Mentorship",
        "company": "The Linux Foundation (LFX Mentorship)",
        "location": "Worldwide (Remote)",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "$3,000 - $6,600 Full Term Stipend",
        "source": "Linux Foundation",
        "url": "https://lfx.linuxfoundation.org/tools/mentorship/",
        "description": "Paid full-time/part-time remote mentorship working directly with core maintainers across cloud-native, Kubernetes, AI, and web infrastructure."
    },
    {
        "title": "GitHub Octernships (Student Tech Internships)",
        "company": "GitHub",
        "location": "Worldwide & India / Asia",
        "region": "Abroad",
        "is_remote": True,
        "stipend": "$500 - $1,500 / month",
        "source": "GitHub Education",
        "url": "https://education.github.com/students/octernships",
        "description": "GitHub's official student paid internship program connecting developers to companies across APAC, Europe, and America."
    }
]

def scout_simplify_jobs(max_results=25):
    url = "https://raw.githubusercontent.com/SimplifyJobs/Summer2025-Internships/dev/README.md"
    results = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=12)
        if resp.status_code != 200:
            return results

        trs = re.findall(r"<tr>[\s\S]*?</tr>", resp.text)
        role_keywords = ["software", "developer", "frontend", "full stack", "ai", "machine learning", "web", "engineer"]
        
        for tr in trs[1:]:
            tds = re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr)
            if len(tds) < 4:
                continue

            company = re.sub(r"<[^>]+>", " ", tds[0]).strip()
            role = re.sub(r"<[^>]+>", " ", tds[1]).strip()
            location = re.sub(r"<[^>]+>", " ", tds[2]).strip()
            
            apply_links = re.findall(r'href="([^"]+)"', tds[3])
            if not apply_links:
                continue
            apply_url = apply_links[0]

            role_lower = role.lower()
            if not any(k in role_lower for k in role_keywords):
                continue

            loc_lower = location.lower()
            is_india = any(c in loc_lower for c in ["india", "bangalore", "bengaluru", "mumbai", "pune", "delhi", "hyderabad"])
            is_remote = "remote" in loc_lower
            region = "India" if is_india else "Abroad"

            location_clean = re.sub(r"\s+", " ", location).strip()
            if not location_clean:
                location_clean = "Remote / US / International"

            if "us" in loc_lower or "ca" in loc_lower or "ny" in loc_lower or "seattle" in loc_lower:
                stipend = "$35 - $55 / hour (Paid)"
            elif "uk" in loc_lower or "london" in loc_lower or "oxford" in loc_lower:
                stipend = "£2,500 - £3,800 / month (Paid)"
            elif "canada" in loc_lower or "toronto" in loc_lower:
                stipend = "CAD $30 - $45 / hour (Paid)"
            elif "singapore" in loc_lower:
                stipend = "SGD 2,000 - 3,500 / month (Paid)"
            elif "japan" in loc_lower or "tokyo" in loc_lower:
                stipend = "¥250,000 - ¥400,000 / month (Paid)"
            else:
                stipend = "Competitive Global Stipend (Paid)"

            results.append({
                "title": role,
                "company": company,
                "location": location_clean,
                "region": region,
                "is_remote": is_remote,
                "stipend": stipend,
                "source": "Global Tech Repos",
                "url": apply_url,
                "description": f"Official {role} internship posting at {company}. Location: {location_clean}. Direct application via portal."
            })

            if len(results) >= max_results:
                break
    except Exception as e:
        print(f"[Global/Simplify] Error: {e}")

    return results

def scout_global_internships(limit=35):
    all_jobs = list(GLOBAL_PRESTIGE_PROGRAMS)
    simplify = scout_simplify_jobs(max_results=limit)
    all_jobs.extend(simplify)
    return all_jobs

if __name__ == "__main__":
    jobs = scout_global_internships(10)
    print(f"Scouted {len(jobs)} global internships")
    for j in jobs[:3]:
        print(j)
