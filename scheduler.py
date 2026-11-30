import time
import threading
from datetime import datetime
from agent_engine import run_scout_cycle
from database import get_connection

_scheduler_running = False
_scheduler_thread = None

def get_schedule_settings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = dict(cursor.fetchall())
    conn.close()
    return {
        "time_1": settings.get("schedule_time_1", "09:00"),
        "time_2": settings.get("schedule_time_2", "18:00"),
        "quota": int(settings.get("quota_per_run", 14))
    }

def update_schedule_settings(time_1, time_2, quota):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE settings SET value = ? WHERE key = 'schedule_time_1'", (time_1,))
    cursor.execute("UPDATE settings SET value = ? WHERE key = 'schedule_time_2'", (time_2,))
    cursor.execute("UPDATE settings SET value = ? WHERE key = 'quota_per_run'", (str(quota),))
    conn.commit()
    conn.close()

def _worker_loop():
    global _scheduler_running
    last_triggered_date_time = None
    print("[Scheduler] Background daemon worker started.")

    while _scheduler_running:
        try:
            cfg = get_schedule_settings()
            now = datetime.now()
            current_hm = now.strftime("%H:%M")
            current_date_hm = f"{now.strftime('%Y-%m-%d')}_{current_hm}"

            # Check if current time matches either slot and hasn't run yet in this exact minute
            if current_hm in [cfg["time_1"], cfg["time_2"]]:
                if last_triggered_date_time != current_date_hm:
                    print(f"[Scheduler] Triggering scheduled scout at {current_hm}...")
                    run_scout_cycle(quota=cfg["quota"])
                    last_triggered_date_time = current_date_hm
            
            # Sleep 30 seconds between checks
            time.sleep(30)
        except Exception as e:
            print(f"[Scheduler] Loop exception: {e}")
            time.sleep(60)

def start_scheduler():
    global _scheduler_running, _scheduler_thread
    if not _scheduler_running:
        _scheduler_running = True
        _scheduler_thread = threading.Thread(target=_worker_loop, daemon=True)
        _scheduler_thread.start()
        return True
    return False

def is_scheduler_active():
    return _scheduler_running

if __name__ == "__main__":
    start_scheduler()
    print("Scheduler running. Press Ctrl+C to exit.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        _scheduler_running = False
