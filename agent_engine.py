import os
import json
from datetime import datetime
from database import init_db, insert_job, get_connection
from matcher import evaluate_job
from scrapers.unstop_scraper import scout_unstop
from scrapers.internshala_scraper import scout_internshala
from scrapers.india_tracker_scraper import scout_india_tracker
from scrapers.global_scraper import scout_global_internships

def run_scout_cycle(quota=15):
    """
    Scouts the web for internships across India and International sources,
    scores them against Aryan's profile, and updates the database.
    """
    init_db()
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting Scout Cycle...")

    raw_candidates = []

    # 1. Scout India Portals (Unstop, Internshala, India Tech Tracker)
    try:
        india_tracker_jobs = scout_india_tracker(limit=25)
        print(f"-> India Tech Tracker found: {len(india_tracker_jobs)}")
        raw_candidates.extend(india_tracker_jobs)
    except Exception as e:
        print(f"Error scouting India Tracker: {e}")

    try:
        unstop_jobs = scout_unstop(limit_per_keyword=6)
        print(f"-> Unstop found: {len(unstop_jobs)}")
        raw_candidates.extend(unstop_jobs)
    except Exception as e:
        print(f"Error scouting Unstop: {e}")

    try:
        internshala_jobs = scout_internshala(max_per_category=6)
        print(f"-> Internshala found: {len(internshala_jobs)}")
        raw_candidates.extend(internshala_jobs)
    except Exception as e:
        print(f"Error scouting Internshala: {e}")

    # 2. Scout Global & Abroad (Fellowships, Vietnam, Malaysia, Singapore, Japan, US, Europe)
    try:
        global_jobs = scout_global_internships(limit=35)
        print(f"-> Global/Abroad found: {len(global_jobs)}")
        raw_candidates.extend(global_jobs)
    except Exception as e:
        print(f"Error scouting Global: {e}")

    print(f"Total raw candidates collected: {len(raw_candidates)}")

    # 3. Process, Score, and Tailor each job
    newly_added = 0
    duplicate_count = 0
    india_added = 0
    abroad_added = 0

    for job in raw_candidates:
        eval_result = evaluate_job(
            title=job.get("title", ""),
            company=job.get("company", ""),
            description=job.get("description", ""),
            location=job.get("location", ""),
            region=job.get("region", "India")
        )

        job["match_score"] = eval_result["match_score"]
        job["tailored_pitch"] = eval_result["tailored_pitch"]
        job["cold_email"] = eval_result.get("cold_email", "")
        job["cover_letter"] = eval_result["cover_letter"]
        job["answers"] = eval_result["answers"]
        job["discovered_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        inserted, job_id = insert_job(job)
        if inserted:
            newly_added += 1
            if job.get("region") == "India":
                india_added += 1
            else:
                abroad_added += 1
        else:
            duplicate_count += 1

    summary = {
        "status": "success",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_scouted": len(raw_candidates),
        "new_internships_added": newly_added,
        "india_added": india_added,
        "abroad_added": abroad_added,
        "duplicate_skipped": duplicate_count
    }

    print(f"Scout cycle complete: {newly_added} new internships saved ({india_added} India, {abroad_added} Abroad).")
    return summary

if __name__ == "__main__":
    summary = run_scout_cycle(15)
    print(json.dumps(summary, indent=2))
