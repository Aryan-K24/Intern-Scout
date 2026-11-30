# InternScout AI — Autonomous Paid Internship Agent
Built for **Aryan Kulkarni** (B.Tech AIML Major, Minor in Design Thinking & Entrepreneurship, RV University).

## Live Access Links
- **Laptop / Local Web Browser**: [http://localhost:5050](http://localhost:5050)
- **Mobile Phone (Same Wi-Fi)**: [http://192.168.0.237:5050](http://192.168.0.237:5050) *(or scan the QR Code on the dashboard)*

---

## What the System Does
1. **Multi-Source Web Scouting**:
   - **India**: Internshala, Unstop (Bangalore, Mumbai, Remote).
   - **Abroad & Global**: Curated international databases (SimplifyJobs / Tech Repos, KAUST Middle East, OIST Japan, SGInnovate Singapore, CERN Switzerland, MLH, LFX) across USA, UK, Canada, Japan, Singapore, Europe, and Global Remote.
   - **Paid Filter**: Only paid internships with stipends (ranging from ₹12k–₹35k/mo in India, and $1,000–$4,000+/mo abroad with housing & visa sponsorship where available).

2. **AI Profile Matcher & Generator (`matcher.py`)**:
   - Scores every job against Aryan's specific background (AIML, Next.js, React, TypeScript, Python, Firebase, PWA, LLM APIs).
   - Dynamically highlights his live projects: **Budget Buddy** (v4 on Play Store), **Sagecampus** (Next.js NIRF portal), **StreamAI** (streaming LLM chat), and his current work at **FlyRank AI**.
   - Generates tailored pitches, full cover letters, and prepared answers to platform screening questions.

3. **1-Click Apply Flow**:
   - Automatically copies the personalized pitch and portfolio links to your clipboard.
   - Launches the direct job application URL in your browser.
   - Automatically marks the role as `Applied` in the tracker.

4. **Automated Twice-Daily Scheduler (`scheduler.py`)**:
   - Runs automatically in the background at **09:00 AM IST** and **06:00 PM IST** (customizable in the UI).
   - Collects and curates a fresh batch of 10–15 high-match paid internships (India + Abroad).

5. **Excel / CSV Synchronization (`database.py`)**:
   - One-click export to `Aryan_Kulkarni_Internships.xlsx` or `.csv` with full application history, statuses, match scores, and notes.

---

## File Structure
```
internship-agent/
├── app.py                # Web dashboard server (Flask, Tailwind, Mobile QR)
├── agent_engine.py       # Orchestrator & scout runner
├── database.py           # SQLite database & Excel/CSV export engine
├── matcher.py            # AI scoring & tailored cover letter/answer generator
├── scheduler.py          # Background daemon running twice-daily cron
├── profile.json          # Aryan's structured profile, skills, and projects
├── internships.db        # SQLite database storing all job listings & statuses
└── scrapers/
    ├── unstop_scraper.py      # Scrapes Unstop internships API
    ├── internshala_scraper.py # Scrapes Internshala for Bangalore, Mumbai, Remote
    └── global_scraper.py      # Scrapes global tech portals & student programs
```

---

## How to Start the Agent Manually
```powershell
cd C:\Users\venka\.gemini\antigravity\scratch\internship-agent
python app.py
```
