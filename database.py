import sqlite3
import os
import re
import json
import shutil
from datetime import datetime
import pandas as pd

ROOT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "internships.db")
_schema_checked = False

_WHOLE_WORD_TERMS = {
    "ai", "ml", "dl", "cv", "ar", "vr", "ui", "ux", "qa", "hr", "pr",
    "go", "r", "c", "c++", "c#", "js", "ts", "db", "sql", "api", "llm",
    "nlp", "rag", "aws", "gcp", "php", "ios", "java", "node", "rust",
    "ruby", "git", "css", "html", "vue", "sde", "swe"
}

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

def _ensure_columns(conn):
    """Safely add new columns to existing SQLite DBs without losing data."""
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(internships)")
    cols = {row[1] for row in cursor.fetchall()}
    if cols and "updated_at" not in cols:
        cursor.execute("ALTER TABLE internships ADD COLUMN updated_at TEXT")
        conn.commit()

def get_connection():
    global _schema_checked
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    if not _schema_checked:
        try:
            _ensure_columns(conn)
            _schema_checked = True
        except sqlite3.OperationalError:
            # Table may not exist yet before init_db()
            pass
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
        updated_at TEXT,
        notes TEXT
    )
    """)
    _ensure_columns(conn)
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

_TOKEN_ALIASES = {
    "bengaluru": ["bangalore", "bengaluru"],
    "bangalore": ["bangalore", "bengaluru"],
    "nextjs": ["nextjs", "next.js"],
    "next.js": ["nextjs", "next.js"],
    "reactjs": ["reactjs", "react.js", "react"],
    "react.js": ["reactjs", "react.js", "react"],
    "nodejs": ["nodejs", "node.js", "node"],
    "node.js": ["nodejs", "node.js", "node"],
}

def _score_search_match(row, query):
    """Word-boundary & multi-token search scorer across job-specific fields only."""
    q = (query or "").strip().lower()
    if not q:
        return True, 0

    tokens = [t for t in re.split(r"[\s,/]+", q) if t]
    if not tokens:
        return True, 0

    title = (row.get("title") or "").lower()
    company = (row.get("company") or "").lower()
    location = (row.get("location") or "").lower()
    region = (row.get("region") or "").lower()
    source = (row.get("source") or "").lower()
    stipend = (row.get("stipend") or "").lower()
    description = (row.get("description") or "").lower()
    notes = (row.get("notes") or "").lower()
    is_remote = bool(row.get("is_remote"))

    loc_meta = f"{location} {region} {source}"
    extra_meta = f"{stipend} {notes}"

    total_score = 0
    for tok in tokens:
        variants = _TOKEN_ALIASES.get(tok, [tok])
        best_tok_score = 0

        for var in variants:
            esc = re.escape(var)
            whole_pat = re.compile(rf"(?<![a-z0-9]){esc}(?![a-z0-9])")
            strict_whole = len(var) <= 3 or var in _WHOLE_WORD_TERMS
            pref_pat = None if strict_whole else re.compile(rf"(?<![a-z0-9]){esc}")

            var_score = 0
            if whole_pat.search(title):
                var_score += 120
            elif pref_pat and pref_pat.search(title):
                var_score += 60

            if whole_pat.search(company):
                var_score += 80
            elif pref_pat and pref_pat.search(company):
                var_score += 45

            if whole_pat.search(loc_meta):
                var_score += 55
            elif pref_pat and pref_pat.search(loc_meta):
                var_score += 35
            if var == "remote" and is_remote and var_score == 0:
                var_score += 45

            if whole_pat.search(extra_meta):
                var_score += 30
            elif pref_pat and pref_pat.search(extra_meta):
                var_score += 20

            if whole_pat.search(description):
                var_score += 20
            elif pref_pat and pref_pat.search(description):
                var_score += 10

            if var_score > best_tok_score:
                best_tok_score = var_score

        if best_tok_score == 0:
            return False, 0

        total_score += best_tok_score

    # Phrase match bonus for multi-word queries
    if len(tokens) > 1:
        if q in title:
            total_score += 100
        elif q in company:
            total_score += 70
        elif q in location or q in description:
            total_score += 25

    return True, total_score

def _effective_timestamp(row, active_status=None):
    """Returns the timestamp relevant to the active view for chronological sorting."""
    if active_status in ("Pending Review", "Applied", "Rejected") or row.get("status") in ("Pending Review", "Applied", "Rejected"):
        return row.get("updated_at") or row.get("applied_at") or row.get("discovered_at") or ""
    return row.get("discovered_at") or row.get("updated_at") or ""

def get_jobs(region=None, status=None, search=None, min_score=None, sort="match", limit=100, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM internships WHERE 1=1"
    params = []

    if region and region != 'All':
        query += " AND region = ?"
        params.append(region)
    if status == 'Open':
        query += " AND status NOT IN ('Applied', 'Rejected', 'Pending Review')"
    elif status and status != 'All':
        query += " AND status = ?"
        params.append(status)
    if min_score is not None:
        query += " AND match_score >= ?"
        params.append(min_score)

    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    # Accurate multi-token word-boundary search & relevance scoring
    search_scores = {}
    if search and search.strip():
        filtered = []
        for r in rows:
            matched, sc = _score_search_match(r, search)
            if matched:
                search_scores[r["id"]] = sc
                filtered.append(r)
        rows = filtered

    # Apply requested sort mode
    if sort == "newest":
        rows.sort(
            key=lambda r: (_effective_timestamp(r, status), r.get("id") or 0),
            reverse=True
        )
    elif sort == "oldest":
        rows.sort(
            key=lambda r: (_effective_timestamp(r, status), r.get("id") or 0),
            reverse=False
        )
    else:
        if search_scores:
            rows.sort(
                key=lambda r: (search_scores.get(r["id"], 0), r.get("match_score") or 0, r.get("discovered_at") or ""),
                reverse=True
            )
        else:
            rows.sort(
                key=lambda r: (r.get("match_score") or 0, r.get("discovered_at") or "", r.get("id") or 0),
                reverse=True
            )

    return rows[offset:offset + limit]

def update_job_status(job_id, status, notes=None):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    applied_at = now_str if status == "Applied" else None
    
    if notes is not None:
        cursor.execute(
            "UPDATE internships SET status = ?, applied_at = COALESCE(?, applied_at), updated_at = ?, notes = ? WHERE id = ?",
            (status, applied_at, now_str, notes, job_id)
        )
    else:
        cursor.execute(
            "UPDATE internships SET status = ?, applied_at = COALESCE(?, applied_at), updated_at = ? WHERE id = ?",
            (status, applied_at, now_str, job_id)
        )
    
    conn.commit()
    conn.close()

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM internships")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Pending Review'")
    pending_review = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Applied'")
    applied = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Rejected'")
    rejected = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM internships WHERE status = 'Interviewing'")
    interviews = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM internships WHERE status NOT IN ('Applied', 'Rejected', 'Pending Review')")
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
        "pending_review": pending_review,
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
