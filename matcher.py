import os
import json
import re

PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")

def load_profile():
    if os.path.exists(PROFILE_PATH):
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def evaluate_job(title, company, description, location="", region="India"):
    profile = load_profile()
    title_lower = (title or "").lower()
    desc_lower = (description or "").lower()
    combined_text = f"{title_lower} {desc_lower} {location.lower()}"

    skills_map = {
        "react": 12,
        "next": 14,
        "typescript": 12,
        "javascript": 10,
        "frontend": 12,
        "full stack": 14,
        "software": 12,
        "python": 12,
        "ai": 14,
        "machine learning": 14,
        "llm": 14,
        "firebase": 8,
        "mobile": 8,
        "android": 8,
        "product": 8
    }

    base_score = 68
    detected_skills = []

    for skill, weight in skills_map.items():
        if skill in combined_text:
            base_score += weight * 0.5
            detected_skills.append(skill.title())

    if any(loc.lower() in combined_text for loc in ["bangalore", "bengaluru", "mumbai", "remote", "singapore", "japan", "switzerland", "germany", "usa", "malaysia", "vietnam"]):
        base_score += 4

    match_score = min(int(round(base_score)), 98)

    # 1. Spaced, High-Impact 2-Sentence Pitch
    tailored_pitch = (
        f"I am a 2nd-year Computer Science Honours student at RV University who learns by taking ambitious software to production—most notably Budget Buddy, a personal finance app I built with Firebase and published directly to the Google Play Store, and Founder Companion (Foundry), an evidence-driven market intelligence platform powered by parallel search and the Gemini API.\n\n"
        f"I also build Python & Playwright automations for campus workflows and have delivered freelance web development for industry clients. I would bring to {company}'s {title} role a deep sense of user trust, fast full-stack execution, and thoughtful engineering."
    )

    # 2. Complete Cold Email / Direct Application Format (Ready for Gmail / Outlook)
    cold_email = f"""Subject: Application: {title} — Aryan Kulkarni

Dear {company} Hiring Team,

I am writing to express my strong interest in the {title} internship at {company}. I am currently in my second year pursuing a B.Tech. in Computer Science and Engineering (Honours) at RV University, Bengaluru. Rather than approaching software development as classroom exercises, I learn by building and shipping working products.

Notable Projects & Live Work:

• Budget Buddy — Google Play Store (https://play.google.com/store/apps/details?id=app.budgetbuddy.finance)
  A personal finance application published directly on the Google Play Store. Built with Firebase Firestore and an offline-first PWA architecture, featuring expense analytics, irregular-income tracking, and goal timeline projections.
  GitHub: https://github.com/Aryan-K24/Budget-Buddy-

• Founder Companion (Foundry) — Live App (https://founder-companion.vercel.app/)
  An evidence-driven market intelligence platform helping early-stage founders evaluate startup ideas. It orchestrates parallel live searches across global competitors, Indian market players, and failed-startup post-mortems with Gemini API synthesis.
  GitHub: https://github.com/Aryan-K24/founder-companion

• StreamAI — Live Assistant
  A real-time streaming AI conversational assistant that renders responses token-by-token with React Context and a clean reducer state pattern.
  GitHub: https://github.com/Aryan-K24/Stream-Ai-chat

• Campus & College Workflow Automations (RV University):
  Engineered custom automation scripts using Python and Playwright to automate repetitive administrative data processing, student record coordination, and club workflows across university activities.

• Industry Freelance Web Development:
  Independently delivered an end-to-end client website for a cybersecurity firm using Figma, HTML, CSS, and JavaScript, managing client requirements and production deployment.

I am eager to bring my hands-on development experience, quick learning curve, and builder's mindset to the {title} role at {company}. I am available for an on-site or remote internship for 3 to 6 months and can join immediately.

I would welcome the opportunity to speak with your team. My resume is attached, and my portfolio and code repositories are linked below.

Best regards,

Aryan Kulkarni
Bengaluru, India | +91 9449537187 | kulkarni.aryan247@gmail.com
Portfolio: https://aryankulkarni.vercel.app/
GitHub: https://github.com/Aryan-K24
LinkedIn: https://www.linkedin.com/in/aryan-kulkarni24/
"""

    # 3. Formal Letter of Motivation
    cover_letter = f"""LETTER OF MOTIVATION
Application for: {title}
Organisation: {company} (Location: {location if location else 'Flexible / Global'})

Dear Hiring Committee and Engineering Team at {company},

I am an undergraduate student pursuing a B.Tech. in Computer Science and Engineering (Honours) at RV University, Bengaluru, India, with an expected graduation in 2027. I am writing to express my earnest interest in the {title} internship opportunity with {company}. Rather than approaching software development as classroom exercises, I am driven by the discipline of building working, resilient products and delivering production software.

My technical foundation is rooted in end-to-end execution:

1. Production Deployment & User Trust — Budget Buddy:
I built Budget Buddy, a personal finance application backed by Firebase Firestore, and took it from initial architectural concept all the way to publication on the Google Play Store (app.budgetbuddy.finance). Engineering a financial tool taught me firsthand that software quality is inseparable from user trust—demanding clean state management, irregular-income tracking models, offline-first reliability, and seamless data handling.

2. Evidence-Based AI Engineering — Founder Companion (Foundry):
To explore applied artificial intelligence, I developed Founder Companion (foundry), a market-intelligence platform designed to help early-stage founders evaluate startup ideas with verifiable evidence rather than generic chatbot encouragement. It coordinates parallel live searches across global competitors, Indian market players, and failed-startup post-mortems with Gemini-based synthesis. Engineering its pipeline with structured outputs, rate limiting, and defensive fallback behavior deepened my respect for LLM reliability, hallucination mitigation, and the safeguards necessary when users make consequential decisions based on AI outputs.

3. Workflow Automations & Practical Scripting:
I have engineered custom automation suites using Python and Playwright to streamline campus operations and student record coordination at RV University. Alongside StreamAI (a token-by-token streaming LLM interface), these automation projects have trained me to automate repetitive friction and build robust, script-driven workflows.

4. Freelance Engineering & Industry Exposure:
Beyond personal products, I have executed independent freelance web development, delivering a production website end-to-end for a cybersecurity client using Figma, HTML, CSS, and JavaScript. This experience strengthened my ability to handle real client specifications, manage delivery scope independently, and build interfaces that bridge usable UX with technical rigor. In parallel, through my current role as an AI Intern at FlyRank AI and as Secretary of the FOSS Club, I am accustomed to taking ownership in collaborative technical environments.

What draws me specifically to {company} is your commitment to high-impact technical standards. I am eager to contribute curiosity, initiative, and an engineer's work ethic to your team, while learning from seasoned mentors who prioritize craftsmanship and dependability.

I am available for an on-site or remote commitment for a 3- to 6-month period. I would welcome the opportunity to discuss how my hands-on background can contribute to your current engineering milestones.

Thank you very much for your time and consideration.

Sincerely,
Aryan Kulkarni
RV University, Bengaluru, India
kulkarni.aryan247@gmail.com | +91 9449537187
Portfolio: https://aryankulkarni.vercel.app/
GitHub: https://github.com/Aryan-K24
LinkedIn: https://www.linkedin.com/in/aryan-kulkarni24/
"""

    answers = {
        "why_hire_you": (
            f"I bridge strong computer science fundamentals at RV University with real-world production grit. "
            f"I have published Budget Buddy to the Google Play Store, engineered Founder Companion using the Gemini API for parallel market research, "
            f"built Python & Playwright automations for university workflows, and delivered freelance web development end-to-end for an industry client. "
            f"I treat user trust, clean architecture, and client ownership as non-negotiables."
        ),
        "relevant_project": (
            f"I engineered Budget Buddy (published on Google Play Store with Firebase Firestore) and Founder Companion (Next.js, TypeScript, Gemini API), "
            f"in addition to Python/Playwright automation suites for campus workflows. "
            f"In Budget Buddy, the core technical hurdle was modeling irregular cash flows and goal projections while maintaining zero UI latency. "
            f"In Founder Companion, the challenge was orchestrating multi-stream parallel web queries with LLM synthesis without hitting rate limits. "
            f"Both products prove my ability to ship dependable software independently."
        ),
        "availability": "Available for a 3 to 6-month internship on-site or remote, ready to join immediately.",
        "location_preference": f"Flexible — on-site at {location if location else 'Bengaluru / Mumbai / Abroad'} or remote."
    }

    return {
        "match_score": match_score,
        "tailored_pitch": tailored_pitch,
        "cold_email": cold_email,
        "cover_letter": cover_letter,
        "answers": answers
    }
