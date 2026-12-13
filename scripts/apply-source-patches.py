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
bad_sql = '''con.execute("UPDATE titles SET published=0 WHERE title LIKE '%Frutópolis%' OR title LIKE '%Madrugada Maluca%' OR title LIKE '%Banana%'")'''
good_sql = '''con.execute("UPDATE titles SET published=0 WHERE title LIKE '%%Frutópolis%%' OR title LIKE '%%Madrugada Maluca%%' OR title LIKE '%%Banana%%'")'''
if good_sql in source:
    print(f"Already patched PostgreSQL LIKE wildcards: {target}")
elif bad_sql in source:
    source = source.replace(bad_sql, good_sql, 1)
    print(f"Escaped PostgreSQL LIKE wildcards: {target}")
else:
    raise SystemExit(f"Expected catalog seed SQL was not found; refusing an unsafe partial patch: {target}")

target.write_text(source, encoding="utf-8")
