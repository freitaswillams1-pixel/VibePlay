#!/usr/bin/env python3
"""Apply small, reviewed fixes to the unpacked Fzueli source archive."""
from pathlib import Path
import sys

target = Path(sys.argv[1] if len(sys.argv) > 1 else "app") / "server.py"
source = target.read_text(encoding="utf-8")
old = '''@app.get("/api/creator/videos/{video_id}/comments")
def creator_comments(video_id:int):
    with db() as con:
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM creator_video_comments c JOIN users u ON u.id=c.user_id WHERE c.video_id=? ORDER BY c.id LIMIT 100",(video_id,)).fetchall()
    return [dict(r) for r in rows]
'''
new = '''@app.get("/api/creator/videos/{video_id}/comments")
def creator_comments(video_id:int):
    with db() as con:
        video=con.execute("SELECT status FROM creator_videos WHERE id=?",(video_id,)).fetchone()
        if not video or video["status"] != "approved":
            raise HTTPException(404,"Vídeo indisponível.")
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM creator_video_comments c JOIN users u ON u.id=c.user_id WHERE c.video_id=? ORDER BY c.id LIMIT 100",(video_id,)).fetchall()
    return [dict(r) for r in rows]
'''
if new in source:
    print(f"Already patched: {target}")
elif old in source:
    source = source.replace(old, new, 1)
    print(f"Applied moderation privacy fix: {target}")
else:
    raise SystemExit(f"Expected comments route was not found; refusing an unsafe partial patch: {target}")

# psycopg 3 treats percent signs as parameter placeholders even in SQL
# statements without parameters. Escape literal LIKE wildcards as %%.
# psycopg 3 interprets percent signs as placeholders when an empty parameter
# tuple is passed. Execute parameterless SQL without a params argument instead.
execute_old = "cur.execute(statement, params or ())"
execute_new = "cur.execute(statement, params) if params else cur.execute(statement)"
if execute_new in source:
    print(f"Already patched parameterless SQL execution: {target}")
elif execute_old in source:
    source = source.replace(execute_old, execute_new, 1)
    print(f"Fixed parameterless SQL execution: {target}")
else:
    raise SystemExit(f"Expected database execute wrapper was not found; refusing an unsafe partial patch: {target}")

target.write_text(source, encoding="utf-8")

# Fzueli 11.0 release metadata and cache invalidation.
app_root = target.parent
for item in app_root.rglob('*'):
    if not item.is_file() or item.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.ico', '.mp4', '.zip', '.woff', '.woff2'}:
        continue
    try:
        text_content = item.read_text(encoding='utf-8')
    except (UnicodeDecodeError, OSError):
        continue
    updated = (text_content.replace('10.0.0', '11.0.0')
                .replace('Fzueli 10.0', 'Fzueli 11.0')
                .replace('FZUELI CLIPS • 10.0', 'FZUELI CLIPS • 11.0')
                .replace('fzueli-shell-v10', 'fzueli-shell-v11'))
    if updated != text_content:
        item.write_text(updated, encoding='utf-8')
        print(f'Updated Fzueli 11.0 release metadata: {item}')

# Re-read after metadata edits so the readiness patch cannot overwrite them.
source = target.read_text(encoding='utf-8')

# Read-only security gate: all application tables must have RLS enabled.
readiness_old = '''    required = ["database_configured", "database_connection_ok", "r2_configured", "r2_connection_ok", "creator_uploads_enabled", "admin_key_configured"]
    return {"version":"11.0.0", "ready_for_public_beta": all(checks[k] for k in required), "checks":checks,
            "warnings":[k for k,v in checks.items() if not v]}
'''
readiness_new = '''    expected_tables = {
        "titles", "episodes", "users", "sessions", "login_attempts", "follows",
        "posts", "post_likes", "post_comments", "reports", "user_watchlist",
        "watch_progress", "creator_videos", "creator_video_likes",
        "creator_video_comments", "creator_video_reports", "creator_live_events",
        "notifications", "content_rights",
    }
    rls_enabled = False
    if USE_POSTGRES and database_connection_ok:
        try:
            with db() as con:
                rls_rows = con.execute("SELECT c.relname, c.relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r'").fetchall()
            rls_state = {row["relname"]: bool(row["relrowsecurity"]) for row in rls_rows}
            rls_enabled = expected_tables.issubset(rls_state) and all(rls_state[name] for name in expected_tables)
        except Exception:
            rls_enabled = False
    checks["rls_enabled_for_application_tables"] = rls_enabled
    required = ["database_configured", "database_connection_ok", "r2_configured", "r2_connection_ok", "creator_uploads_enabled", "admin_key_configured", "rls_enabled_for_application_tables"]
    return {"version":"11.0.0", "ready_for_public_beta": all(checks[k] for k in required), "checks":checks,
            "warnings":[k for k,v in checks.items() if not v]}
'''
if readiness_old in source:
    source = source.replace(readiness_old, readiness_new, 1)
    target.write_text(source, encoding='utf-8')
    print('Added read-only Supabase RLS readiness gate.')
elif readiness_new in source:
    print('Supabase RLS readiness gate already present.')
else:
    raise SystemExit('Expected readiness block not found; refusing partial release patch.')
