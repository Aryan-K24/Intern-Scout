import sqlite3
import os
import json
import shutil
from datetime import datetime
import pandas as pd

ROOT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "internships.db")

def get_db_path():
    if os.environ.get("VERCEL") == "1":
        tmp_path = "/tmp/internships.db"
        if not os.path.exists(tmp_path) and os.path.exists(ROOT_DB_PATH):
            try:
                shutil.copyfile(ROOT_DB_PATH, tmp_path)
            except Exception:
                pass
        return tmp_path if os.path.exists(tmp_path) else ROOT_DB_PATH
    return ROOT_DB_PATH

DB_PATH = get_db_path()

def get_connection():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS internships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_key TEXT UNIQUE,
        title TEXT NOT NULL,
        company TEXT NOT NULL,
        location TEXT,
        region TEXT DEFAULT 'India',
        is_remote INTEGER DEFAULT 0,
        stipend TEXT DEFAULT 'Paid',
        source TEXT,
        url TEXT NOT NULL,
        description TEXT,
        match_score INTEGER DEFAULT 0,
        tailored_pitch TEXT,
        cover_letter TEXT,
        answers TEXT,
        status TEXT DEFAULT 'Discovered',
        cold_email TEXT,
        discovered_at TEXT,
        applied_at TEXT,
        notes TEXT
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    # Set default settings if not exists
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('schedule_time_1', '09:00')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('schedule_time_2', '18:00')")
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('quota_per_run', '12')")
    conn.commit()
    conn.close()

def make_job_key(company, title, url):
    comp_clean = "".join(filter(str.isalnum, (company or "").lower()))
    title_clean = "".join(filter(str.isalnum, (title or "").lower()))
    url_id = url.split("?")[0].strip("/").split("/")[-1]
    return f"{comp_clean}_{title_clean}_{url_id}"[:100]

def insert_job(job):
    """Inserts a job. Returns (inserted: bool, job_id: int)"""
    conn = get_connection()
    cursor = conn.cursor()
    key = job.get("job_key") or make_job_key(job.get("company", ""), job.get("title", ""), job.get("url", ""))
    
    discovered_at = job.get("discovered_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        cursor.execute("""
        INSERT INTO internships (
            job_key, title, company, location, region, is_remote, stipend,
            source, url, description, match_score, tailored_pitch, cover_letter,
            cold_email, answers, status, discovered_at, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            key,
            job.get("title", "Untitled Role"),
            job.get("company", "Confidential"),
            job.get("location", "Location Not Specified"),
            job.get("region", "India"),
            1 if job.get("is_remote") else 0,
            job.get("stipend", "Paid"),
            job.get("source", "Web Scout"),
            job.get("url", "#"),
            job.get("description", ""),
            job.get("match_score", 70),
            job.get("tailored_pitch", ""),
            job.get("cover_letter", ""),
            job.get("cold_email", ""),
            json.dumps(job.get("answers", {})),
            job.get("status", "Discovered"),
            discovered_at,
            job.get("notes", "")
        ))
        conn.commit()
        job_id = cursor.lastrowid
        conn.close()
        return True, job_id
    except sqlite3.IntegrityError:
        conn.close()
        return False, None

def get_jobs(region=None, status=None, search=None, min_score=None, limit=100, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM internships WHERE 1=1"
    params = []

    if region and region != 'All':
        query += " AND region = ?"
        params.append(region)
    if status == 'Open':
        query += " AND status NOT IN ('Applied', 'Rejected')"
    elif status and status != 'All':
        query += " AND status = ?"
        params.append(status)
    if search:
        query += " AND (title LIKE ? OR company LIKE ? OR location LIKE ? OR description LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term, term])
    if min_score is not None:
        query += " AND match_score >= ?"
        params.append(min_score)

    query += " ORDER BY match_score DESC, discovered_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def update_job_status(job_id, status, notes=None):
    conn = get_connection()
    cursor = conn.cursor()
    applied_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if status == "Applied" else None
    
    if notes is not None:
        cursor.execute("UPDATE internships SET status = ?, applied_at = COALESCE(applied_at, ?), notes = ? WHERE id = ?", (status, applied_at, notes, job_id))
    else:
        cursor.execute("UPDATE internships SET status = ?, applied_at = COALESCE(applied_at, ?) WHERE id = ?", (status, applied_at, job_id))
    
    conn.commit()
    conn.close()

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM internships")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Applied'")
    applied = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Rejected'")
    rejected = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Interviewing'")
    interviews = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE status NOT IN ('Applied', 'Rejected')")
    open_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE region = 'India'")
    india_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE region = 'Abroad'")
    abroad_count = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(match_score) FROM internships")
    avg_score = cursor.fetchone()[0] or 0

    conn.close()
    return {
        "total": total,
        "applied": applied,
        "rejected": rejected,
        "interviews": interviews,
        "open_count": open_count,
        "pending": open_count,
        "india_count": india_count,
        "abroad_count": abroad_count,
        "avg_match_score": round(avg_score, 1)
    }

def export_to_excel(output_path=None):
    if not output_path:
        base_dir = "/tmp" if os.environ.get("VERCEL") == "1" else os.path.dirname(os.path.abspath(__file__))
        output_path = os.path.join(base_dir, "internships_tracker.xlsx")
    
    conn = get_connection()
    df = pd.read_sql_query("""
    SELECT 
        id as 'ID',
        title as 'Job Title',
        company as 'Company',
        location as 'Location',
        region as 'Region',
        case when is_remote = 1 then 'Yes' else 'No' end as 'Remote',
        stipend as 'Stipend',
        match_score as 'Match Score (%)',
        status as 'Application Status',
        source as 'Platform',
        url as 'Job URL',
        discovered_at as 'Discovered Date',
        applied_at as 'Applied Date',
        tailored_pitch as 'AI Pitch Summary',
        notes as 'My Notes'
    FROM internships
    ORDER BY match_score DESC, discovered_at DESC
    """, conn)
    conn.close()

    # Write to Excel with formatting
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Internship Applications')
        workbook = writer.book
        worksheet = writer.sheets['Internship Applications']
        # Autofit column widths
        for col in worksheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            worksheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

    return output_path

def export_to_csv(output_path=None):
    if not output_path:
        base_dir = "/tmp" if os.environ.get("VERCEL") == "1" else os.path.dirname(os.path.abspath(__file__))
        output_path = os.path.join(base_dir, "internships_tracker.csv")
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM internships ORDER BY match_score DESC, discovered_at DESC", conn)
    conn.close()
    df.to_csv(output_path, index=False)
    return output_path
