from __future__ import annotations
import os, sqlite3, secrets, mimetypes, subprocess, shutil, re, json, hashlib, hmac, time, uuid, jwt, tempfile, contextlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, List
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    import psycopg
    from psycopg.rows import tuple_row
except ImportError:
    psycopg = None
    tuple_row = None

BASE = Path(__file__).resolve().parent
MEDIA = BASE / "media"
STATIC = BASE / "static"
DB_PATH = BASE / os.getenv("DATABASE_PATH", "vibeplay.db")
SUPABASE_DB_URL = (os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL") or "").strip()
USE_POSTGRES = bool(SUPABASE_DB_URL)
MEDIA.mkdir(exist_ok=True)
STATIC.mkdir(exist_ok=True)
ADMIN_API_KEY = os.getenv("VIBEPLAY_ADMIN_KEY", "")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
CREATOR_UPLOADS_ENABLED = os.getenv("CREATOR_UPLOADS_ENABLED", "false").lower() == "true"
CREATOR_MEDIA_DIR = Path(os.getenv("CREATOR_MEDIA_DIR", str(BASE / "creator_media"))).expanduser()
CREATOR_MAX_UPLOAD_MB = max(10, min(500, int(os.getenv("CREATOR_MAX_UPLOAD_MB", "500"))))
CREATOR_STORAGE_QUOTA_MB = max(50, min(2000, int(os.getenv("CREATOR_STORAGE_QUOTA_MB", "500"))))
CREATOR_MAX_VIDEO_SECONDS = max(60, min(1800, int(os.getenv("CREATOR_MAX_VIDEO_SECONDS", "600"))))
FFPROBE = os.getenv("FFPROBE_PATH", "ffprobe")
# Cloudflare R2 (API compatível com S3). Todas as credenciais ficam no servidor.
R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID", "").strip()
R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID", "").strip()
R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
R2_BUCKET_NAME = os.getenv("R2_BUCKET_NAME", "").strip()
R2_PUBLIC_BASE_URL = os.getenv("R2_PUBLIC_BASE_URL", "").strip().rstrip("/")
R2_ENDPOINT_URL = os.getenv("R2_ENDPOINT_URL", "").strip() or (f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com" if R2_ACCOUNT_ID else "")
R2_CONFIGURED = bool(R2_ENDPOINT_URL and R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY and R2_BUCKET_NAME)
LIVEKIT_URL = os.getenv("LIVEKIT_URL", "").strip()
if LIVEKIT_URL.startswith("https://"): LIVEKIT_URL = "wss://" + LIVEKIT_URL[8:]
elif LIVEKIT_URL.startswith("http://"): LIVEKIT_URL = "ws://" + LIVEKIT_URL[7:]
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY", "").strip()
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "").strip()
LIVEKIT_CONFIGURED = bool(LIVEKIT_URL and LIVEKIT_API_KEY and LIVEKIT_API_SECRET)
FFMPEG = os.getenv("FFMPEG_PATH", "ffmpeg")

app = FastAPI(title="Fzueli API", version="12.0.0", description="Plataforma imersiva de entretenimento, vídeos e comunidade Fzueli")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:8000").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Key", "Authorization"],
)

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(self), geolocation=()")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    return response


class _HybridRow(dict):
    """Linha compatível com sqlite3.Row: aceita row['campo'] e row[0]."""
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)

class _PgCursor:
    def __init__(self, cursor, lastrowid=None):
        self._cursor = cursor
        self.lastrowid = lastrowid
        self.rowcount = cursor.rowcount
        self._columns = [c.name for c in (cursor.description or [])]
    def _row(self, row):
        return _HybridRow(zip(self._columns, row)) if row is not None else None
    def fetchone(self): return self._row(self._cursor.fetchone())
    def fetchall(self): return [self._row(r) for r in self._cursor.fetchall()]

class _PgConnection:
    _SERIAL_TABLES = {"titles", "episodes", "users", "posts", "post_comments", "reports", "creator_videos", "creator_video_comments", "creator_video_reports", "creator_live_events", "notifications"}
    def __init__(self, url):
        self.raw = psycopg.connect(url, row_factory=tuple_row, connect_timeout=12)
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None: self.raw.commit()
            else: self.raw.rollback()
        finally: self.raw.close()
        return False
    def execute(self, sql, params=()):
        statement = sql.strip()
        if statement.upper() == "PRAGMA FOREIGN_KEYS=ON":
            cur = self.raw.cursor(); cur.execute("SELECT 1 WHERE FALSE"); return _PgCursor(cur)
        pragma = re.match(r"PRAGMA\s+table_info\((\w+)\)", statement, re.I)
        if pragma:
            table = pragma.group(1).lower()
            cur = self.raw.cursor()
            cur.execute("SELECT ordinal_position, column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s ORDER BY ordinal_position", (table,))
            return _PgCursor(cur)
        statement = re.sub(r"(\w+)\s*=\s*\?\s+COLLATE\s+NOCASE", r"LOWER(\1)=LOWER(?)", statement, flags=re.I)
        if re.match(r"CREATE\s+TABLE", statement, re.I):
            statement = re.sub(r"INTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT", "BIGSERIAL PRIMARY KEY", statement, flags=re.I)
            statement = re.sub(r"\bINTEGER\b", "BIGINT", statement, flags=re.I)
            statement = re.sub(r"\bREAL\b", "DOUBLE PRECISION", statement, flags=re.I)
            statement = re.sub(r"\s+COLLATE\s+NOCASE", "", statement, flags=re.I)
        # Psycopg interpreta '%' como marcador quando recebe uma lista de parâmetros.
        # Escapamos os '%' literais (por exemplo, padrões LIKE '%texto%') antes
        # de converter os placeholders SQLite '?' para PostgreSQL '%s'.
        if params:
            statement = statement.replace("%", "%%")
        statement = statement.replace("?", "%s")
        match = re.match(r"INSERT\s+INTO\s+(\w+)", statement, re.I)
        wants_id = bool(match and match.group(1).lower() in self._SERIAL_TABLES and " RETURNING " not in statement.upper())
        if wants_id: statement += " RETURNING id"
        cur = self.raw.cursor()
        try:
            cur.execute(statement, params) if params else cur.execute(statement)
            lastrowid = None
            if wants_id:
                row = cur.fetchone()
                if row: lastrowid = row[0]
            return _PgCursor(cur, lastrowid)
        except Exception as exc:
            if psycopg and isinstance(exc, psycopg.IntegrityError):
                raise sqlite3.IntegrityError(str(exc)) from exc
            raise
    def executemany(self, sql, seq_of_params):
        # Mantém compatibilidade com as operações em lote usadas pela API
        # quando o banco de produção é PostgreSQL/Supabase.
        statement = sql.strip()
        statement = re.sub(r"(\w+)\s*=\s*\?\s+COLLATE\s+NOCASE", r"LOWER(\1)=LOWER(?)", statement, flags=re.I)
        # Também protege curingas LIKE em comandos executados em lote.
        statement = statement.replace("%", "%%").replace("?", "%s")
        cur = self.raw.cursor()
        cur.executemany(statement, seq_of_params)
        return _PgCursor(cur)

def db():
    if USE_POSTGRES:
        if psycopg is None:
            raise RuntimeError("SUPABASE_DB_URL foi configurada, mas psycopg não está instalado.")
        return _PgConnection(SUPABASE_DB_URL)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS titles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, synopsis TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'Outros',
            genre TEXT NOT NULL DEFAULT 'Geral',
            kind TEXT NOT NULL DEFAULT 'video',
            poster_url TEXT NOT NULL DEFAULT '',
            published INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title_id INTEGER NOT NULL REFERENCES titles(id) ON DELETE CASCADE,
            title TEXT NOT NULL, synopsis TEXT NOT NULL DEFAULT '',
            episode_number INTEGER NOT NULL DEFAULT 1,
            media_file TEXT NOT NULL DEFAULT '',
            media_url TEXT NOT NULL DEFAULT '',
            playback_type TEXT NOT NULL DEFAULT 'none',
            duration_seconds INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )""")
        # Migração compatível com bancos criados em versões anteriores.
        title_columns = {row[1] for row in con.execute("PRAGMA table_info(titles)").fetchall()}
        if "genre" not in title_columns:
            con.execute("ALTER TABLE titles ADD COLUMN genre TEXT NOT NULL DEFAULT 'Geral'")
        columns = {row[1] for row in con.execute("PRAGMA table_info(episodes)").fetchall()}
        if "media_url" not in columns:
            con.execute("ALTER TABLE episodes ADD COLUMN media_url TEXT NOT NULL DEFAULT ''")
        if "audio_tracks_json" not in columns:
            con.execute("ALTER TABLE episodes ADD COLUMN audio_tracks_json TEXT NOT NULL DEFAULT '[]'")
        if "subtitle_tracks_json" not in columns:
            con.execute("ALTER TABLE episodes ADD COLUMN subtitle_tracks_json TEXT NOT NULL DEFAULT '[]'")
        con.execute("PRAGMA foreign_keys=ON")
        # VibePlay 4.0: contas, sincronização e comunidade. Migração aditiva.
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL, bio TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 1
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at INTEGER NOT NULL, created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS login_attempts (
            login_key TEXT PRIMARY KEY, attempts INTEGER NOT NULL DEFAULT 0,
            window_started INTEGER NOT NULL, blocked_until INTEGER NOT NULL DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS follows (
            follower_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            followed_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL, PRIMARY KEY(follower_id, followed_id), CHECK(follower_id<>followed_id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            body TEXT NOT NULL, created_at TEXT NOT NULL, is_hidden INTEGER NOT NULL DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS post_likes (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL, PRIMARY KEY(user_id, post_id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS post_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, body TEXT NOT NULL,
            created_at TEXT NOT NULL, is_hidden INTEGER NOT NULL DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE, comment_id INTEGER REFERENCES post_comments(id) ON DELETE CASCADE,
            reason TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open'
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS user_watchlist (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title_id INTEGER NOT NULL REFERENCES titles(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL, PRIMARY KEY(user_id, title_id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS watch_progress (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
            position REAL NOT NULL DEFAULT 0, duration REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL, PRIMARY KEY(user_id, episode_id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS creator_videos (id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,title TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',file_name TEXT NOT NULL,mime_type TEXT NOT NULL,size_bytes INTEGER NOT NULL,duration_seconds INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'pending',views INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL,reviewed_at TEXT)""")
        creator_columns = {row[1] for row in con.execute("PRAGMA table_info(creator_videos)").fetchall()}
        if "duration_seconds" not in creator_columns:
            con.execute("ALTER TABLE creator_videos ADD COLUMN duration_seconds INTEGER NOT NULL DEFAULT 0")
        con.execute("""CREATE TABLE IF NOT EXISTS creator_video_likes (user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,video_id INTEGER NOT NULL REFERENCES creator_videos(id) ON DELETE CASCADE,created_at TEXT NOT NULL,PRIMARY KEY(user_id,video_id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS creator_video_comments (id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,video_id INTEGER NOT NULL REFERENCES creator_videos(id) ON DELETE CASCADE,body TEXT NOT NULL,created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS creator_video_reports (id INTEGER PRIMARY KEY AUTOINCREMENT,reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,video_id INTEGER NOT NULL REFERENCES creator_videos(id) ON DELETE CASCADE,reason TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'open',created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS creator_live_events (id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,title TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',scheduled_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'scheduled',created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            kind TEXT NOT NULL, entity_id INTEGER NOT NULL DEFAULT 0,
            message TEXT NOT NULL, created_at TEXT NOT NULL, read_at TEXT NOT NULL DEFAULT ''
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS content_rights (
            title_id INTEGER PRIMARY KEY REFERENCES titles(id) ON DELETE CASCADE,
            license_type TEXT NOT NULL DEFAULT 'unverified', source_url TEXT NOT NULL DEFAULT '',
            territories TEXT NOT NULL DEFAULT '', valid_until TEXT NOT NULL DEFAULT '',
            streaming_allowed INTEGER NOT NULL DEFAULT 0, commercial_use INTEGER NOT NULL DEFAULT 0,
            music_cleared INTEGER NOT NULL DEFAULT 0, dubbing_cleared INTEGER NOT NULL DEFAULT 0,
            subtitles_cleared INTEGER NOT NULL DEFAULT 0, artwork_cleared INTEGER NOT NULL DEFAULT 0,
            verification_status TEXT NOT NULL DEFAULT 'pending', verified_at TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT ''
        )""")
        if USE_POSTGRES:
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_username_lower_uq ON users (LOWER(username))")
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_uq ON users (LOWER(email))")

        # Cover foreign-key lookups used by feeds, moderation, notifications,
        # account deletion and creator dashboards. CREATE IF NOT EXISTS is safe
        # to run on every startup and does not alter or remove existing records.
        for index_sql in (
            "CREATE INDEX IF NOT EXISTS idx_creator_live_events_user_id ON creator_live_events(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_video_comments_user_id ON creator_video_comments(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_video_comments_video_id ON creator_video_comments(video_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_video_likes_video_id ON creator_video_likes(video_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_video_reports_reporter_id ON creator_video_reports(reporter_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_video_reports_video_id ON creator_video_reports(video_id)",
            "CREATE INDEX IF NOT EXISTS idx_creator_videos_user_id ON creator_videos(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_episodes_title_id ON episodes(title_id)",
            "CREATE INDEX IF NOT EXISTS idx_follows_followed_id ON follows(followed_id)",
            "CREATE INDEX IF NOT EXISTS idx_notifications_actor_id ON notifications(actor_id)",
            "CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_post_comments_post_id ON post_comments(post_id)",
            "CREATE INDEX IF NOT EXISTS idx_post_comments_user_id ON post_comments(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_post_likes_post_id ON post_likes(post_id)",
            "CREATE INDEX IF NOT EXISTS idx_posts_user_id ON posts(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_reports_comment_id ON reports(comment_id)",
            "CREATE INDEX IF NOT EXISTS idx_reports_post_id ON reports(post_id)",
            "CREATE INDEX IF NOT EXISTS idx_reports_reporter_id ON reports(reporter_id)",
            "CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_watchlist_title_id ON user_watchlist(title_id)",
            "CREATE INDEX IF NOT EXISTS idx_watch_progress_episode_id ON watch_progress(episode_id)",
        ):
            con.execute(index_sql)

init_db()

# Catálogo inicial de obras clássicas com fontes externas e licenças indicadas
# pela curadoria SoapBox Stream / Internet Archive. Os arquivos não são copiados
# para o Render: o navegador transmite diretamente da origem.
SEED_CATALOG = [
    {
        "title": "The General (1926)",
        "genre": "Aventura",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/3/36/The_General_%281926%29_-_Movie_Poster.png",
        "synopsis": "Comédia de aventura silenciosa estrelada por Buster Keaton. Fonte: Internet Archive. Obra identificada como domínio público pela curadoria SoapBox Stream. A VibePlay apenas transmite o arquivo externo.",
        "category": "Clássicos",
        "kind": "film",
        "episode": "Filme completo",
        "url": "https://dn800209.us.archive.org/0/items/The_General_Buster_Keaton/The_General.mp4",
    },
    {
        "title": "His Girl Friday (1940)",
        "genre": "Comédia",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/6/6e/His_Girl_Friday_%281940_poster%29.jpg",
        "synopsis": "Comédia clássica de ritmo acelerado sobre jornalismo e relacionamentos. Fonte: Internet Archive. Obra identificada como domínio público pela curadoria SoapBox Stream. A VibePlay apenas transmite o arquivo externo.",
        "category": "Comédia",
        "kind": "film",
        "episode": "Filme completo",
        "url": "https://dn800306.us.archive.org/0/items/his_girl_friday/his_girl_friday.mp4",
    },
    {
        "title": "Detour (1945)",
        "genre": "Film noir",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/4/47/Detour_%28poster%29.jpg",
        "synopsis": "Suspense noir sobre um músico que acaba envolvido em uma sequência de acontecimentos perigosos. Fonte: Internet Archive. Obra identificada como domínio público pela curadoria SoapBox Stream. A VibePlay apenas transmite o arquivo externo.",
        "category": "Suspense",
        "kind": "film",
        "episode": "Filme completo",
        "url": "https://dn800203.us.archive.org/0/items/Detour/Detour.mp4",
    },
    {
        "title": "Meet John Doe (1941)",
        "genre": "Drama",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/3/36/Poster_-_Meet_John_Doe_08.jpg",
        "synopsis": "Drama clássico sobre um homem comum que se torna símbolo de um movimento popular. Fonte: Internet Archive. Obra identificada como domínio público pela curadoria SoapBox Stream. A VibePlay apenas transmite o arquivo externo.",
        "category": "Drama",
        "kind": "film",
        "episode": "Filme completo",
        "url": "https://dn801202.us.archive.org/0/items/meet_john_doe/meet_john_doe.mp4",
    },
    {
        "title": "Angel and the Badman (1947)",
        "genre": "Faroeste",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/c/c3/Angel_badman.jpg",
        "synopsis": "Faroeste clássico com John Wayne. Fonte: Internet Archive. Obra identificada como domínio público pela curadoria SoapBox Stream. A VibePlay apenas transmite o arquivo externo.",
        "category": "Faroeste",
        "kind": "film",
        "episode": "Filme completo",
        "url": "https://dn600302.us.archive.org/0/items/angel_and_the_badman/angel_and_the_badman.mp4",
    },
    {
        "title": "The Adventures of Ozzie and Harriet — episódio Chess Set",
        "genre": "Comédia",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/0/09/Ivan_Bonar_in_The_Adventures_of_Ozzie_and_Harriet_%28Chess_Set%29.jpg",
        "synopsis": "Episódio de televisão clássica. Fonte: Internet Archive. A curadoria SoapBox Stream identifica o item como CC0/PDM (domínio público). A VibePlay apenas transmite o arquivo externo.",
        "category": "Série clássica",
        "kind": "series",
        "episode": "Chess Set",
        "url": "https://dn600206.us.archive.org/0/items/OzzieHarriet--Chess_Set/OzzieHarriet1314_Chess_Set.mp4",
    },

    {
        "title": "Betty Boop's Ker-Choo (1932)",
        "genre": "Animação clássica",
        "poster_url": "https://archive.org/services/img/BettyBoopsKerChoo",
        "synopsis": "Curta Fleischer de 1932 com Betty Boop, Bimbo e Koko. O registro do Wikimedia Commons indica copyright não renovado nos Estados Unidos; direitos territoriais e da cópia devem ser conferidos antes de uso comercial.",
        "category": "Animação",
        "kind": "film",
        "episode": "Curta completo",
        "url": "https://archive.org/download/Betty_Boops_Ker_Choo_1932/Betty_Boops_Ker-Cho_1933_512kb.mp4",
    },
    {
        "title": "Betty Boop: Poor Cinderella (1934)",
        "genre": "Fantasia musical",
        "poster_url": "https://archive.org/services/img/Betty_Boop_Poor_Cinderella_1934",
        "synopsis": "Curta colorido de 1934 em que Betty interpreta Cinderela. O arquivo de imagem/filme do Commons informa copyright não renovado nos Estados Unidos; confirme a situação territorial antes de uso comercial.",
        "category": "Animação",
        "kind": "film",
        "episode": "Curta completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/8/8f/Poor_Cinderella_%281934%29.webm",
    },
    {
        "title": "Mysterious Mose (1930)",
        "genre": "Animação clássica",
        "poster_url": "https://archive.org/services/img/Mysterious_Mose_1930",
        "synopsis": "Talkartoon de 1930 produzido pela Fleischer Studios. A publicação original é anterior a 1931 e o arquivo no Commons está marcado como domínio público nos Estados Unidos.",
        "category": "Animação",
        "kind": "film",
        "episode": "Curta completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/7/77/Mysterious_Mose_%281930%29.webm",
    },
    {
        "title": "Popeye: Ali Baba's Forty Thieves (1937)",
        "genre": "Aventura animada",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/c/cc/Popeye_the_Sailor_Meets_Ali_Baba%27s_Forty_Thieves_%281937%29_-_Poster.jpg",
        "synopsis": "Aventura colorida de Popeye e Olive Oyl, com trilha sonora mono. O Internet Archive identifica o item como domínio público nos Estados Unidos; marcas e direitos territoriais continuam exigindo cuidado.",
        "category": "Animação",
        "kind": "film",
        "episode": "Desenho completo",
        "url": "https://archive.org/download/PopeyeAliBaba/PopeyeAliBaba_512kb.mp4",
    },

    {
        "title": "Tung Tung Tung Sahur — Curtas IA",
        "genre": "Brainrot / Humor IA",
        "poster_url": "/posters/sahur.svg",
        "synopsis": "Um exemplo do fenômeno de personagens absurdos criados com IA. Curta de Xenopaw incorporado pelo player oficial do YouTube; personagem e vídeo pertencem aos respectivos titulares.",
        "category": "IA e Viral",
        "kind": "series",
        "episode": "The Unusual Taste of Tung Tung Tung Sahur",
        "url": "https://www.youtube-nocookie.com/embed/cwIYiddz4xU?rel=0",
    },
    {
        "title": "Big Buck Bunny (2008)",
        "genre": "Animação 3D / Comédia",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/88/Big_Buck_Bunny_alt.webm/960px-Big_Buck_Bunny_alt.webm.jpg",
        "synopsis": "Curta de animação 3D da Blender Foundation: um coelho gigante enfrenta três roedores provocadores. Licenciado sob Creative Commons Atribuição 3.0 (CC BY 3.0). A exibição mantém os créditos originais; a VibePlay não é afiliada à Blender Foundation.",
        "category": "Animação",
        "kind": "film",
        "episode": "Filme completo — WebM 720p",
        "url": "https://upload.wikimedia.org/wikipedia/commons/8/88/Big_Buck_Bunny_alt.webm",
    },
    {
        "title": "Elephants Dream (2006)", "genre": "Animação 3D / Ficção científica",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/02/Elephants_Dream%28HQ%29.webm/500px-Elephants_Dream%28HQ%29.webm.jpg",
        "synopsis": "O primeiro open movie da Blender Foundation: uma viagem surreal por uma máquina impossível. Filme sob CC BY-SA 2.5; mantenha a atribuição e a licença indicada.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/0/02/Elephants_Dream%28HQ%29.webm"
    },
    {
        "title": "Spring (2019)", "genre": "Fantasia / Animação 3D",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a5/Spring_-_Blender_Open_Movie.webm/960px-Spring_-_Blender_Open_Movie.webm.jpg",
        "synopsis": "Uma jovem pastora e seu cão enfrentam espíritos antigos para manter o ciclo da vida. Produção Blender Foundation, CC BY 4.0.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/a/a5/Spring_-_Blender_Open_Movie.webm"
    },
    {
        "title": "Coffee Run (2020)", "genre": "Drama / Animação 3D",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3f/Coffee_Run_-_Blender_Open_Movie-full_movie.webm/960px-Coffee_Run_-_Blender_Open_Movie-full_movie.webm.jpg",
        "synopsis": "Uma corrida por café conduz uma jovem por lembranças de um relacionamento. Curta Blender Foundation, CC BY 4.0.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Coffee_Run_-_Blender_Open_Movie-full_movie.webm"
    },
    {
        "title": "Sprite Fright (2021)", "genre": "Terror / Comédia / Animação",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/74/Sprite_Fright_-_Open_Movie_by_Blender_Studio.webm/960px-Sprite_Fright_-_Open_Movie_by_Blender_Studio.webm.jpg",
        "synopsis": "Um grupo de jovens encontra criaturas misteriosas em uma floresta isolada. Comédia de terror dos anos 1980 em estilo de animação, Blender Studio, CC BY 4.0.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/7/74/Sprite_Fright_-_Open_Movie_by_Blender_Studio.webm"
    },
    {
        "title": "WING IT! (2023)", "genre": "Comédia / Animação",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/38/WING_IT%21_-_Blender_Open_Movie-full_movie.webm/960px-WING_IT%21_-_Blender_Open_Movie-full_movie.webm.jpg",
        "synopsis": "Um engenheiro recebe a visita inesperada de um aspirante a piloto e os dois acabam em uma aventura aérea. Blender Studio, CC BY 4.0.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/3/38/WING_IT%21_-_Blender_Open_Movie-full_movie.webm"
    },
    {
        "title": "Tears of Steel (2012)",
        "genre": "Ficção científica / Ação",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cb/Tears_of_Steel_1080p.webm/640px-Tears_of_Steel_1080p.webm.jpg",
        "synopsis": "Uma equipe tenta impedir uma ameaça tecnológica em Amsterdã, combinando atores reais e efeitos visuais. Curta de ficção científica da Blender Foundation, licenciado em Creative Commons Atribuição 3.0 (CC BY 3.0).",
        "category": "Ficção científica", "kind": "film", "episode": "Filme completo — 12 min",
        "url": "https://upload.wikimedia.org/wikipedia/commons/c/cb/Tears_of_Steel_1080p.webm"
    },
    {
        "title": "Charge (2022)",
        "genre": "Ficção científica / Animação 3D",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7a/Charge_-_Blender_Open_Movie-full_movie.webm/640px-Charge_-_Blender_Open_Movie-full_movie.webm.jpg",
        "synopsis": "Em um futuro com escassez de energia, um homem invade uma fábrica de baterias e encontra um robô de segurança. Curta da Blender Studio, licenciado em Creative Commons Atribuição 4.0 (CC BY 4.0).",
        "category": "Ficção científica", "kind": "film", "episode": "Filme completo — 4 min",
        "url": "https://upload.wikimedia.org/wikipedia/commons/7/7a/Charge_-_Blender_Open_Movie-full_movie.webm"
    },
    {
        "title": "Caminandes: Gran Dillama (2013)", "genre": "Comédia / Animação",
        "poster_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7c/Caminandes_-_Gran_Dillama_-_Blender_Foundation%27s_new_Open_Movie.webm/960px-Caminandes_-_Gran_Dillama_-_Blender_Foundation%27s_new_Open_Movie.webm.jpg",
        "synopsis": "Koro, uma lhama teimosa, enfrenta um novo desafio nas paisagens da Patagônia. Curta Blender Institute, CC BY-SA 3.0.",
        "category": "Animação", "kind": "film", "episode": "Filme completo",
        "url": "https://upload.wikimedia.org/wikipedia/commons/7/7c/Caminandes_-_Gran_Dillama_-_Blender_Foundation%27s_new_Open_Movie.webm"
    }
    ,{
        "title": "Cosmos Laundromat: First Cycle (2015)", "genre": "Fantasia / Ficção científica",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/36/Cosmos_Laundromat_-_First_Cycle_-_Official_Blender_Foundation_release.webm/640px-Cosmos_Laundromat_-_First_Cycle_-_Official_Blender_Foundation_release.webm.jpg",
        "synopsis": "Em uma ilha desolada, uma ovelha encontra um vendedor excêntrico que oferece uma vida extraordinária. Piloto de longa-metragem da Blender Foundation, 12 min 11 s, Creative Commons CC BY-SA 3.0.",
        "category": "Fantasia", "kind": "film", "episode": "Filme completo — 12 min",
        "url": "https://upload.wikimedia.org/wikipedia/commons/3/36/Cosmos_Laundromat_-_First_Cycle_-_Official_Blender_Foundation_release.webm"
    },
    {
        "title": "Glass Half (2015)", "genre": "Comédia / Animação",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/02/Glass_Half_-_Blender_Open_Movie-full_movie.webm/640px-Glass_Half_-_Blender_Open_Movie-full_movie.webm.jpg",
        "synopsis": "Dois personagens discutem sobre arte e gosto pessoal em uma galeria. Curta da Blender Foundation, 3 min 13 s, CC BY 4.0.",
        "category": "Comédia", "kind": "film", "episode": "Filme completo — 3 min",
        "url": "https://upload.wikimedia.org/wikipedia/commons/0/02/Glass_Half_-_Blender_Open_Movie-full_movie.webm"
    },
    {
        "title": "Hero (2018)", "genre": "Fantasia / Animação 2D",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/HERO_-_Blender_Open_Movie-full_movie.webm/640px-HERO_-_Blender_Open_Movie-full_movie.webm.jpg",
        "synopsis": "Uma jovem heroína enfrenta desafios em uma animação que demonstra a técnica Grease Pencil do Blender. Blender Foundation, 3 min 57 s, CC BY 4.0.",
        "category": "Fantasia", "kind": "film", "episode": "Filme completo — 4 min",
        "url": "https://upload.wikimedia.org/wikipedia/commons/a/a9/HERO_-_Blender_Open_Movie-full_movie.webm"
    }

]

def is_allowed_remote_url(url: str) -> bool:
    from urllib.parse import urlparse
    try:
        parsed = urlparse((url or "").strip())
        host = (parsed.hostname or "").lower()
        allowed_host = host in {"upload.wikimedia.org", "download.blender.org", "archive.org", "www.archive.org"} or host.endswith(".us.archive.org")
        return parsed.scheme == "https" and allowed_host and parsed.path.lower().endswith((".mp4", ".webm", ".ogv"))
    except Exception:
        return False


def seed_public_catalog():
    now = datetime.now(timezone.utc).isoformat()
    with db() as con:
        old_fruit = con.execute("SELECT id FROM titles WHERE title=?", ("Frutópolis: Histórias de Frutas (IA)",)).fetchone()
        new_fruit = con.execute("SELECT id FROM titles WHERE title=?", ("Frutópolis: Frutas Humanizadas — Original VibePlay",)).fetchone()
        if old_fruit and new_fruit and old_fruit["id"] != new_fruit["id"]:
            con.execute("UPDATE episodes SET title_id=? WHERE title_id=?", (new_fruit["id"], old_fruit["id"]))
            con.execute("DELETE FROM titles WHERE id=?", (old_fruit["id"],))
        elif old_fruit and not new_fruit:
            con.execute("UPDATE titles SET title=? WHERE id=?", ("Frutópolis: Frutas Humanizadas — Original VibePlay", old_fruit["id"]))
        con.execute("UPDATE titles SET synopsis=? WHERE title=?", (
            "Série de curtas originais de humor com frutas humanizadas, romance, rivalidades e reviravoltas. Os episódios próprios são hospedados pela VibePlay e reproduzidos no player interno.",
            "Frutópolis: Frutas Humanizadas — Original VibePlay"))
        for item in SEED_CATALOG:
            exists = con.execute("SELECT id FROM titles WHERE title=?", (item["title"],)).fetchone()
            if exists:
                con.execute("UPDATE titles SET genre=?, synopsis=?, poster_url=CASE WHEN poster_url='' OR poster_url LIKE '/posters/%' OR title='Big Buck Bunny (2008)' THEN ? ELSE poster_url END WHERE id=?",
                            (item.get("genre", "Geral"), item.get("synopsis", ""), item.get("poster_url", ""), exists["id"]))
                if item.get("url"):
                    ep = con.execute("SELECT id FROM episodes WHERE title_id=? ORDER BY episode_number LIMIT 1", (exists["id"],)).fetchone()
                    if ep and is_allowed_remote_url(item["url"]):
                        con.execute("UPDATE episodes SET media_url=?,media_file='',playback_type='remote' WHERE id=?", (item["url"], ep["id"]))
                continue
            cur = con.execute(
                "INSERT INTO titles(title,synopsis,category,genre,kind,poster_url,published,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (item["title"], item["synopsis"], item["category"], item.get("genre", "Geral"), item["kind"], item.get("poster_url", ""), 1, now),
            )
            local_file = item.get("local_file", "")
            media_url = item.get("url", "")
            playback_type = "file" if local_file else ("youtube" if "youtube" in media_url else ("remote" if media_url.startswith(("https://upload.wikimedia.org/", "https://download.blender.org/")) else "external"))
            con.execute(
                "INSERT INTO episodes(title_id,title,synopsis,episode_number,media_file,media_url,playback_type,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (cur.lastrowid, item["episode"], "Produção original VibePlay." if local_file else "Reprodução pela fonte associada.", 1, local_file, media_url, playback_type, now),
            )
        # Recupera títulos de catálogo que estavam ocultos apenas pelo filtro de origem.
        for ep in con.execute("SELECT id,media_url FROM episodes WHERE media_url<>''").fetchall():
            if is_allowed_remote_url(ep["media_url"]):
                con.execute("UPDATE episodes SET playback_type='remote' WHERE id=?", (ep["id"],))
        # Conteúdos robóticos de protótipo ficam fora do catálogo público; filmes clássicos permanecem.
        con.execute("UPDATE titles SET published=0 WHERE title LIKE '%Frutópolis%' OR title LIKE '%Madrugada Maluca%' OR title LIKE '%Banana%'")
        con.execute("DELETE FROM episodes WHERE title LIKE '%Banana%'")
        con.execute("UPDATE titles SET published=0 WHERE title LIKE '%Madrugada Maluca%' OR title LIKE '%Banana%'")
        # Remove o episódio externo antigo para que a série de frutas abra somente os episódios próprios.
        fruit_title = con.execute("SELECT id FROM titles WHERE title=?", ("Frutópolis: Frutas Humanizadas — Original VibePlay",)).fetchone()
        if fruit_title:
            con.execute("DELETE FROM episodes WHERE title_id=? AND playback_type='youtube'", (fruit_title["id"],))
        con.execute("DELETE FROM episodes WHERE title LIKE '%Banana%'")
        anime_title = "Namakura Gatana (1917) — O Sabre Cego"
        anime = con.execute("SELECT id FROM titles WHERE title=?", (anime_title,)).fetchone()
        if not anime:
            cur = con.execute("INSERT INTO titles(title,synopsis,category,genre,kind,poster_url,published,created_at) VALUES(?,?,?,?,?,?,?,?)", (anime_title, "Curta japonês de 1917 sobre um samurai que testa sua nova espada. Uma das animações japonesas mais antigas preservadas. Obra indicada como domínio público no Wikimedia Commons; cópia restaurada hospedada no Commons e exibida no player VibePlay.", "Anime", "Anime clássico / História", "film", "https://upload.wikimedia.org/wikipedia/commons/thumb/b/bf/Kouichi_Jun%27ichi_-_Namakura_Gatana_%281917%29_-_4-minute_restored_version.webm/640px--Kouichi_Jun%27ichi_-_Namakura_Gatana_%281917%29_-_4-minute_restored_version.webm.jpg", 1, now))
            anime_id = cur.lastrowid
        else:
            anime_id = anime["id"]
        anime_url = "https://upload.wikimedia.org/wikipedia/commons/b/bf/Kouichi_Jun%27ichi_-_Namakura_Gatana_%281917%29_-_4-minute_restored_version.webm"
        if not con.execute("SELECT id FROM episodes WHERE title_id=?", (anime_id,)).fetchone():
            con.execute("INSERT INTO episodes(title_id,title,synopsis,episode_number,media_url,playback_type,created_at) VALUES(?,?,?,?,?,?,?)", (anime_id, "Curta completo — 4 min 19 s", "Direção: Jun'ichi Kōuchi. Cópia restaurada do Wikimedia Commons.", 1, anime_url, "remote", now))

if os.getenv("VIBEPLAY_SKIP_SEED", "false").lower() != "true":
    seed_public_catalog()

# Séries abertas/independentes. YouTube é incorporado a partir dos canais oficiais,
# sem baixar ou re-hospedar os arquivos; cada vídeo continua sob controle do titular.
SERIES_SEED = [
    {
        "title": "The Normal Mfer — Temporada 1",
        "category": "Séries modernas", "genre": "Animação / Comédia adulta",
        "poster_url": "https://pbs.twimg.com/media/HI3-7KwW0AAgjoP.jpg",
        "synopsis": "Comédia animada contemporânea sobre Mfer e Leaf, dois jovens tentando se conectar em meio à vida digital. Temporada 1 anunciada como completa, com 10 episódios no canal oficial CC0 Studios. A VibePlay incorpora vídeos públicos do canal, sem copiar ou hospedar os arquivos.",
        "credits": "Arte promocional: CC0 Studios. Vídeos: CC0 Studios / The Hive Studio. Exibição por incorporação oficial do YouTube; a página do programa informa dez episódios gratuitos, mas os direitos de redistribuição fora das plataformas oficiais não foram confirmados.",
        "episodes": [
            (1, "Episódio 1 — Pilot", "csG9y7mANTY"),
            (5, "Episódio 5 — Shoot Your Shot", "FfF7Ow0pH18"),
            (9, "Episódio 9", "V7pVtAHEzwM"),
            (10, "Episódio 10 — Homecoming", "VJqnQynuxyQ"),
            (11, "Temporada 1 completa — compilação", "v9QVBEMw2L8"),
        ]
    },
    {
        "title": "Clover Chaos — Fase 1 e Fase 2",
        "category": "Séries modernas", "genre": "Animação / Aventura / Mistério",
        "poster_url": "https://img.youtube.com/vi/KRkx658fbEk/hqdefault.jpg",
        "synopsis": "Série independente de animação sobre Pat e seus amigos, envolvidos em mistérios interdimensionais. A página oficial lista cinco episódios publicados; a VibePlay incorpora os vídeos oficiais do canal indicado pelo próprio site. Licença de redistribuição fora do YouTube não foi confirmada, por isso não há cópia local.",
        "credits": "Fonte: Clover Animations, cloverchaos.com. Miniatura oficial do episódio 1; reprodução por incorporação oficial do YouTube, não hospedada pela VibePlay. Todos os direitos dos episódios reservados aos criadores.",
        "episodes": [
            (1, "Episódio 1 — The Bucket List", "KRkx658fbEk"),
            (2, "Episódio 2 — A Tale Of Incidents", "1GT0ThpLdV0"),
            (3, "Episódio 3 — Back To Reality", "3AxVSqjbE0s"),
            (4, "Episódio 4 — A Fading Shamrock", "K3Da51RfROM"),
            (5, "Episódio 5 — Taradiddle", "R8kc1_Nusrs"),
        ]
    },
    {
        "title": "Morevna — Anime de Ficção Científica",
        "category": "Anime", "genre": "Anime / Ficção científica",
        "poster_url": "https://public-files.gumroad.com/i42h4n478ahbykkpbqtaq8skpdao",
        "synopsis": "Anime independente que reimagina um conto tradicional russo em um universo futurista de veículos, heróis e robôs ciborgues. Dois episódios em inglês identificados: 3.0.2 e 4.0.2. O projeto declara Creative Commons Atribuição-CompartilhaIgual (CC BY-SA 4.0).",
        "credits": "Vídeos e pôster: Morevna Project. Episódios identificados sob CC BY-SA 4.0; créditos musicais originais preservados na publicação-fonte.",
        "episodes": [
            (3, "Episódio 3.0.2 — English", "ecVv2IB7f5k"),
            (4, "Episódio 4.0.2 — English", "PqEY8hsCNcs"),
        ]
    },
    {
        "title": "SideWays — Roving Web Series",
        "category": "Documentários", "genre": "Documentário / Histórias reais",
        "poster_url": "/posters/sideways.svg",
        "synopsis": "Websérie documental independente sobre iniciativas e pessoas que mostram caminhos alternativos de vida e trabalho. A página oficial declara licença Creative Commons CC BY-SA e autoriza projeções comerciais com atribuição. Esta versão inclui os episódios 9 e 11, cujos players oficiais do Vimeo foram confirmados; o episódio 10 fica de fora por restrição específica de música.",
        "credits": "SideWays, Roving WebSeries. CC BY-SA; crédito obrigatório e compartilhamento sob a mesma licença quando houver adaptação.",
        "episodes": [
            (9, "Episódio 9 — A shepherd on the outskirts of Paris", "https://player.vimeo.com/video/169139199?byline=0&portrait=0&title=0"),
            (11, "Episódio 11 — Beautiful Wine? Beautiful Life!", "https://player.vimeo.com/video/299736109?byline=0&portrait=0&title=0"),
        ]
    },
    {
        "title": "Descobertas de Kaia — Temporada 1",
        "category": "Animação", "genre": "Animação brasileira / Aventura / Educação",
        "poster_url": "https://img.youtube.com/vi/QtPQpxtMiM0/hqdefault.jpg",
        "synopsis": "Série brasileira de animação 3D da Hype Entertainment. Kaia e seus amigos exploram ciência, sustentabilidade e convivência em episódios curtos. Os dois episódios listados são vídeos publicados pela produção no YouTube, em português; a VibePlay incorpora o player oficial e não hospeda os arquivos.",
        "credits": "Descobertas de Kaia — Hype Entertainment. Vídeos incorporados do canal oficial da produção. A incorporação mantém o player e as condições do YouTube; não representa licença para baixar, re-hospedar ou redistribuir os episódios.",
        "episodes": [
            (1, "O robô que comia árvores", "QtPQpxtMiM0"),
            (2, "Kaia pelo Sistema Solar", "LM7mQPcNws0"),
        ]
    },
    {
        "title": "Johnny Test — Compilações oficiais em português",
        "category": "Animação", "genre": "Animação / Comédia / Aventura",
        "poster_url": "https://img.youtube.com/vi/wskl5SyX9TQ/hqdefault.jpg",
        "synopsis": "Johnny e seu cachorro falante Dukey vivem confusões causadas pelas invenções de suas irmãs Susan e Mary. Esta entrada reúne vídeos/compilações publicados no canal verificado Johnny Test Português — WildBrain. Não representa temporadas completas: são compilações oficiais em português incorporadas pelo player do YouTube, sem download ou hospedagem dos episódios pela VibePlay.",
        "credits": "Johnny Test © WildBrain / respectivos titulares. Vídeos publicados no canal verificado Johnny Test Português — WildBrain. A VibePlay apenas incorpora o player oficial; disponibilidade e incorporação podem mudar por decisão do titular.",
        "episodes": [
            (1, "Compilação oficial — Johnny irresistível (aprox. 1 hora)", "wskl5SyX9TQ"),
            (2, "Compilação oficial — 101 Johnnies", "f3ykrx4S1cU"),
        ]
    },
    {
        "title": "Z Nation — Guia para assistir",
        "category": "Séries", "genre": "Ação / Terror / Ficção pós-apocalíptica",
        "poster_url": "https://image.tmdb.org/t/p/w600_and_h900_bestv2/zfo5mkkTuL4l0lsFr5joieVfXLr.jpg",
        "synopsis": "Série de ação e terror com 5 temporadas e 68 episódios. A disponibilidade brasileira foi identificada em serviços como Pluto TV e Plex, mas esses serviços não fornecem à VibePlay uma licença de incorporação ou retransmissão. Esta página é um guia: o botão abre a página de disponibilidade, e os episódios não são reproduzidos dentro da VibePlay.",
        "credits": "Z Nation © titular(es) dos direitos. Arte promocional identificada via TMDB. Guia de disponibilidade: JustWatch Brasil. A VibePlay não hospeda nem retransmite episódios desta série.",
        "episodes": [
            (1, "Consultar disponibilidade oficial — Pluto TV / Plex", "https://www.justwatch.com/br/serie/z-nation")
        ]
    },
    {
        "title": "Peppa Pig em Português — Episódios oficiais",
        "category": "Animação", "genre": "Animação / Família / Comédia",
        "poster_url": "https://img.youtube.com/vi/RYEiy9fbTmk/hqdefault.jpg",
        "synopsis": "Seleção de episódios completos publicados no canal oficial Peppa Pig em Português Brasil. Áudio em português brasileiro. A VibePlay usa somente a incorporação dos vídeos oficiais, sem baixar ou armazenar os episódios; disponibilidade pode variar conforme o titular e o YouTube.",
        "credits": "Peppa Pig © Astley Baker Davies Ltd / Entertainment One UK Ltd. Vídeos do canal oficial Peppa Pig em Português Brasil. Reprodução por incorporação do YouTube; direitos da obra permanecem com seus titulares.",
        "episodes": [
            (1, "A casa subterrânea! — Episódio completo", "RYEiy9fbTmk"),
            (2, "A nova van de camping — Episódio completo", "aFwUecVfMMc"),
        ]
    },
    {
        "title": "Pepper & Carrot Motion Comic",
        "category": "Animação", "genre": "Fantasia / Aventura",
        "poster_url": "https://upload.wikimedia.org/wikipedia/commons/1/18/Morevna_Project_-_Pepper%26Carrot_%28animated_comic%29_-_Episode_6_-_The_Potion_Contest_-_Cover_thumbnail.png",
        "synopsis": "As aventuras de Pepper, uma jovem bruxa, e seu gato Carrot em um mundo de fantasia. O projeto oficial lista os episódios 3, 4, 5 e 6 como lançados; este pacote adiciona o episódio 6, cujo vídeo oficial e licença CC BY-SA 4.0 foram confirmados. Os demais ficam para inclusão quando seus endereços oficiais de reprodução forem confirmados.",
        "credits": "Morevna Project; obra original Pepper & Carrot de David Revoy. Episódio 6 sob CC BY-SA 4.0. Reprodução incorporada do canal oficial Morevna Project.",
        "episodes": [
            (6, "Episódio 6 — The Potion Contest", "cTb1_w8hvqY"),
        ]
    },
]

def seed_series_catalog():
    now = datetime.now(timezone.utc).isoformat()
    with db() as con:
        for series in SERIES_SEED:
            row = con.execute("SELECT id FROM titles WHERE title=?", (series["title"],)).fetchone()
            if row:
                tid = row["id"]
                con.execute("UPDATE titles SET synopsis=?,category=?,genre=?,kind='series',poster_url=?,published=1 WHERE id=?",
                            (series["synopsis"],series["category"],series["genre"],series["poster_url"],tid))
            else:
                cur = con.execute("INSERT INTO titles(title,synopsis,category,genre,kind,poster_url,published,created_at) VALUES(?,?,?,?,?,?,1,?)",
                                  (series["title"],series["synopsis"],series["category"],series["genre"],"series",series["poster_url"],now))
                tid = cur.lastrowid
            for number, label, source in series["episodes"]:
                if str(source).startswith("https://player.vimeo.com/video/"):
                    url, playback = source, "vimeo"
                elif str(source).startswith("https://www.justwatch.com/br/serie/z-nation"):
                    url, playback = source, "external"
                else:
                    url, playback = f"https://www.youtube-nocookie.com/embed/{source}?rel=0&playsinline=1", "youtube"
                ep = con.execute("SELECT id FROM episodes WHERE title_id=? AND episode_number=?", (tid,number)).fetchone()
                if ep:
                    con.execute("UPDATE episodes SET title=?,media_url=?,media_file='',playback_type=? WHERE id=?", (label,url,playback,ep["id"]))
                else:
                    con.execute("INSERT INTO episodes(title_id,title,synopsis,episode_number,media_url,playback_type,created_at) VALUES(?,?,?,?,?,?,?)",
                                (tid,label,series["credits"],number,url,playback,now))
if os.getenv("VIBEPLAY_SKIP_SEED", "false").lower() != "true":
    seed_series_catalog()

def require_admin(x_admin_key: Optional[str] = Header(default=None)):
    if not ADMIN_API_KEY:
        raise HTTPException(503, "Painel administrativo desativado: configure VIBEPLAY_ADMIN_KEY no ambiente.")
    if not x_admin_key or not secrets.compare_digest(x_admin_key, ADMIN_API_KEY):
        raise HTTPException(401, "Chave administrativa inválida.")
    return True

class TitleIn(BaseModel):
    title: str = Field(min_length=1, max_length=140)
    synopsis: str = Field(default="", max_length=3000)
    category: str = Field(default="Outros", max_length=40)
    genre: str = Field(default="Geral", max_length=40)
    kind: str = Field(default="video", pattern="^(video|series|film)$")
    poster_url: str = Field(default="", max_length=1000)
    published: bool = False

class RightsIn(BaseModel):
    license_type: str = Field(min_length=2, max_length=80)
    source_url: str = Field(default="", max_length=1000)
    territories: str = Field(default="", max_length=500)
    valid_until: str = Field(default="", max_length=40)
    streaming_allowed: bool = False
    commercial_use: bool = False
    music_cleared: bool = False
    dubbing_cleared: bool = False
    subtitles_cleared: bool = False
    artwork_cleared: bool = False
    verification_status: str = Field(default="pending", pattern="^(pending|verified|rejected)$")
    notes: str = Field(default="", max_length=3000)

class EpisodeIn(BaseModel):
    title: str = Field(min_length=1, max_length=140)
    synopsis: str = Field(default="", max_length=3000)
    episode_number: int = Field(default=1, ge=1, le=9999)

class EpisodeSourceIn(BaseModel):
    source_url: str = Field(min_length=8, max_length=2000)

class MediaTrackIn(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    label: str = Field(min_length=1, max_length=60)
    language: str = Field(min_length=2, max_length=12)
    url: str = Field(min_length=4, max_length=1000)

class EpisodeTracksIn(BaseModel):
    audio_tracks: List[MediaTrackIn] = Field(default_factory=list, max_length=8)
    subtitle_tracks: List[MediaTrackIn] = Field(default_factory=list, max_length=8)

def classify_source(url: str):
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.netloc:
        raise HTTPException(400, "Use um endereço HTTPS válido.")
    host = parsed.netloc.lower().split(":")[0]
    video_id = ""
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch": video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/", "/live/")): video_id = parsed.path.split("/")[2]
    if video_id:
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
            raise HTTPException(400, "Não foi possível reconhecer o ID do vídeo do YouTube.")
        return "youtube", f"https://www.youtube-nocookie.com/embed/{video_id}?rel=0&playsinline=1&autoplay=1"
    if is_allowed_remote_url(url):
        return "remote", url.strip()
    if parsed.path.lower().endswith((".mp4", ".webm", ".m3u8", ".ogv")):
        return ("hls" if parsed.path.lower().endswith(".m3u8") else "external"), url.strip()
    raise HTTPException(400, "Formato não reconhecido. Use link do YouTube ou URL direta HTTPS de MP4, WebM ou M3U8.")

def title_dict(r):
    return {k: r[k] for k in r.keys()}

def episode_track_metadata(media_file: str, audio_json: str = "[]", subtitle_json: str = "[]"):
    try:
        audio = json.loads(audio_json or "[]")
        subtitles = json.loads(subtitle_json or "[]")
    except (TypeError, json.JSONDecodeError):
        audio, subtitles = [], []
    if audio or subtitles:
        return {"audio_tracks": audio, "subtitle_tracks": subtitles}
    stem = Path(media_file or "").stem
    if stem not in {"frutopolis_ep01", "frutopolis_ep02", "madrugada_ep01"}:
        return {"audio_tracks": [], "subtitle_tracks": []}
    base = "/media"
    return {
        "audio_tracks": [
            {"id":"pt", "label":"Português (voz sintetizada)" ,"language":"pt-BR", "url":f"{base}/audio/{stem}_pt.mp3"},
            {"id":"en", "label":"English (synthetic voice)", "language":"en", "url":f"{base}/audio/{stem}_en.mp3"}
        ],
        "subtitle_tracks": [
            {"id":"pt", "label":"Português", "language":"pt-BR", "url":f"{base}/subtitles/{stem}_pt.vtt"},
            {"id":"en", "label":"English", "language":"en", "url":f"{base}/subtitles/{stem}_en.vtt"}
        ]
    }

def _r2_client():
    if not R2_CONFIGURED:
        raise RuntimeError("Cloudflare R2 não configurado")
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("Dependência boto3 ausente") from exc
    return boto3.client(
        "s3", endpoint_url=R2_ENDPOINT_URL,
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        region_name="auto", config=Config(signature_version="s3v4")
    )

def _is_r2_key(name: str) -> bool:
    return bool(name and name.startswith("r2://"))

def _r2_key(name: str) -> str:
    return name[5:] if _is_r2_key(name) else name

def _store_creator_file(local_path: Path, object_key: str, content_type: str) -> str:
    if R2_CONFIGURED:
        _r2_client().upload_file(str(local_path), R2_BUCKET_NAME, object_key,
            ExtraArgs={"ContentType": content_type})
        return "r2://" + object_key
    target = CREATOR_MEDIA_DIR / Path(object_key).name
    shutil.copyfile(local_path, target)
    return target.name

def _delete_creator_file(name: str) -> None:
    if _is_r2_key(name):
        if R2_CONFIGURED:
            _r2_client().delete_object(Bucket=R2_BUCKET_NAME, Key=_r2_key(name))
        return
    path = (CREATOR_MEDIA_DIR / name).resolve()
    if CREATOR_MEDIA_DIR.resolve() in path.parents:
        path.unlink(missing_ok=True)

def _creator_file_exists(name: str) -> bool:
    if _is_r2_key(name):
        if not R2_CONFIGURED: return False
        try:
            _r2_client().head_object(Bucket=R2_BUCKET_NAME, Key=_r2_key(name))
            return True
        except Exception:
            return False
    path = (CREATOR_MEDIA_DIR / name).resolve()
    return CREATOR_MEDIA_DIR.resolve() in path.parents and path.is_file()

def _creator_play_url(name: str) -> str:
    key = _r2_key(name)
    if R2_PUBLIC_BASE_URL:
        from urllib.parse import quote
        return R2_PUBLIC_BASE_URL + "/" + "/".join(quote(part) for part in key.split("/"))
    return _r2_client().generate_presigned_url(
        "get_object", Params={"Bucket": R2_BUCKET_NAME, "Key": key}, ExpiresIn=3600
    )

@app.get("/api/health")
def health():
    return {"status":"ok", "service":"fzueli-api", "version":"12.0.0", "database":{"provider":"supabase-postgres" if USE_POSTGRES else "sqlite","supabase_postgres_configured":USE_POSTGRES}, "storage":{"provider":"cloudflare-r2" if R2_CONFIGURED else "disabled", "r2_configured":R2_CONFIGURED},
            "features":{"catalog":True,"internal_player":True,"accounts":True,"account_sync":True,
            "profiles":True,"community_posts":True,"comments":True,"likes":True,"follows":True,
            "reports":True,"content_rights_registry":True,"watchlist_sync":True,"watch_progress_sync":True,"admin_catalog":True,
            "local_recommendations":True,"subtitles":True,"audio_tracks":True,"moderation_queue":True,
            "creator_dashboard":True,"creator_uploads":CREATOR_UPLOADS_ENABLED and R2_CONFIGURED,"creator_video_moderation":True,"cloudflare_r2":R2_CONFIGURED,"creator_storage_quota_mb":CREATOR_STORAGE_QUOTA_MB,"creator_max_video_seconds":CREATOR_MAX_VIDEO_SECONDS,
            "live_scheduling":True,"live_broadcasting":LIVEKIT_CONFIGURED,"email_verification":False,"password_reset":False,"monetization":False},
            "notes":["Para produção, configure SUPABASE_DB_URL com a connection string PostgreSQL do Supabase.",
                     "Configure e teste as credenciais Cloudflare R2 antes de habilitar uploads de criadores.",
                     "Transmissão ao vivo depende das credenciais LiveKit; agendamento funciona sem elas."]}

@app.get("/api/system/readiness")
def system_readiness():
    database_connection_ok = False
    registration_db_ready = False
    try:
        with db() as con:
            con.execute("SELECT 1").fetchone()
            if USE_POSTGRES:
                role_check = con.execute(
                    "SELECT (r.rolsuper OR r.rolbypassrls) AND "
                    "has_table_privilege(current_user,'public.users','SELECT') AND "
                    "has_table_privilege(current_user,'public.users','INSERT') "
                    "FROM pg_roles r WHERE r.rolname=current_user"
                ).fetchone()
                registration_db_ready = bool(role_check and role_check[0])
            else:
                registration_db_ready = True
        database_connection_ok = True
    except Exception:
        database_connection_ok = False
        registration_db_ready = False
    r2_connection_ok = False
    if R2_CONFIGURED:
        try:
            _r2_client().head_bucket(Bucket=R2_BUCKET_NAME)
            r2_connection_ok = True
        except Exception:
            r2_connection_ok = False
    checks = {
        "database_configured": USE_POSTGRES,
        "database_connection_ok": database_connection_ok,
        "registration_db_ready": registration_db_ready,
        "r2_configured": R2_CONFIGURED,
        "r2_connection_ok": r2_connection_ok,
        "creator_uploads_enabled": CREATOR_UPLOADS_ENABLED and R2_CONFIGURED,
        "livekit_configured": LIVEKIT_CONFIGURED,
        "admin_key_configured": bool(ADMIN_API_KEY),
    }
    expected_tables = {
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

    # Public beta must not expose catalog entries whose streaming permission has
    # not been explicitly recorded and verified. Keep the content rows intact;
    # this is a readiness gate, not a destructive migration.
    published_rights_ok = False
    commercial_rights_ok = False
    try:
        with db() as con:
            rights_rows = con.execute(
                """SELECT t.id AS title_id,r.verification_status,r.streaming_allowed,
                          r.source_url,r.territories,r.valid_until,r.commercial_use,
                          r.music_cleared,r.dubbing_cleared,r.subtitles_cleared,r.artwork_cleared
                   FROM titles t LEFT JOIN content_rights r ON r.title_id=t.id
                   WHERE t.published=1"""
            ).fetchall()
        published_rights_ok = bool(rights_rows)
        commercial_rights_ok = bool(rights_rows)
        for rights in rights_rows:
            valid = bool(
                rights["verification_status"] == "verified"
                and rights["streaming_allowed"]
                and str(rights["source_url"] or "").startswith("https://")
                and bool(str(rights["territories"] or "").strip())
            )
            if valid and rights["valid_until"]:
                try:
                    expiry = datetime.fromisoformat(str(rights["valid_until"]).replace("Z", "+00:00"))
                    if expiry.tzinfo is None:
                        expiry = expiry.replace(tzinfo=timezone.utc)
                    valid = expiry > datetime.now(timezone.utc)
                except ValueError:
                    valid = False
            published_rights_ok = published_rights_ok and valid
            commercial_rights_ok = commercial_rights_ok and valid and all(
                bool(rights[key]) for key in (
                    "commercial_use", "music_cleared", "dubbing_cleared",
                    "subtitles_cleared", "artwork_cleared"
                )
            )
    except Exception:
        published_rights_ok = False
        commercial_rights_ok = False
    checks["published_content_rights_verified"] = published_rights_ok
    checks["commercial_content_rights_verified"] = commercial_rights_ok

    required = ["database_configured", "database_connection_ok", "registration_db_ready", "r2_configured", "r2_connection_ok", "creator_uploads_enabled", "admin_key_configured", "rls_enabled_for_application_tables", "published_content_rights_verified"]
    return {"version":"12.0.0", "ready_for_public_beta": all(checks[k] for k in required), "checks":checks,
            "warnings":[k for k,v in checks.items() if not v]}


def _has_verified_streaming_rights(con, title_id: int) -> bool:
    rights = con.execute(
        "SELECT verification_status,streaming_allowed,source_url,territories,valid_until "
        "FROM content_rights WHERE title_id=?",
        (title_id,)
    ).fetchone()
    if not rights:
        return False
    if not (
        rights["verification_status"] == "verified"
        and bool(rights["streaming_allowed"])
        and str(rights["source_url"] or "").startswith("https://")
        and bool(str(rights["territories"] or "").strip())
    ):
        return False
    if rights["valid_until"]:
        try:
            expiry = datetime.fromisoformat(str(rights["valid_until"]).replace("Z", "+00:00"))
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if expiry <= datetime.now(timezone.utc):
                return False
        except ValueError:
            return False
    return True


@app.get("/api/catalog")
def catalog(category: Optional[str] = None, genre: Optional[str] = None):
    allowed_remote_sql = "(e.playback_type='remote' AND (e.media_url LIKE 'https://upload.wikimedia.org/%' OR e.media_url LIKE 'https://download.blender.org/%' OR e.media_url LIKE 'https://archive.org/%' OR e.media_url LIKE 'https://www.archive.org/%' OR e.media_url LIKE 'https://%.us.archive.org/%'))"
    external_guide_sql = "(e.playback_type='external' AND e.media_url='https://www.justwatch.com/br/serie/z-nation')"
    playable_sql = "((e.playback_type='file' AND e.media_file<>'') OR (e.playback_type='youtube' AND e.media_url LIKE 'https://www.youtube-nocookie.com/embed/%') OR (e.playback_type='vimeo' AND e.media_url LIKE 'https://player.vimeo.com/video/%') OR " + allowed_remote_sql + " OR " + external_guide_sql + ")"
    clauses = ["published=1", "EXISTS (SELECT 1 FROM episodes e WHERE e.title_id=titles.id AND " + playable_sql + ")", "NOT EXISTS (SELECT 1 FROM episodes e WHERE e.title_id=titles.id AND NOT " + playable_sql + ")", "title NOT LIKE '%Madrugada Maluca%'", "title NOT LIKE '%Frutópolis%'", "title NOT LIKE '%Banana%'"]
    params = []
    if category and category.lower() != "todos":
        clauses.append("category=?"); params.append(category)
    if genre and genre.lower() != "todos":
        clauses.append("genre=?"); params.append(genre)
    with db() as con:
        rows = con.execute("SELECT * FROM titles WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC", params).fetchall()
        result = []
        for r in rows:
            # Older catalog entries must pass the same rights gate as new publications.
            if not _has_verified_streaming_rights(con, r["id"]):
                continue
            item = title_dict(r)
            eps = con.execute("SELECT id,title,episode_number,playback_type,duration_seconds,media_file,audio_tracks_json,subtitle_tracks_json FROM episodes WHERE title_id=? ORDER BY episode_number", (r["id"],)).fetchall()
            item["episodes"] = []
            for e in eps:
                ep = title_dict(e)
                ep.update(episode_track_metadata(e["media_file"], e["audio_tracks_json"], e["subtitle_tracks_json"]))
                ep.pop("media_file", None)
                item["episodes"].append(ep)
            result.append(item)
        return result

@app.get("/api/catalog/{title_id}")
def get_title(title_id: int):
    with db() as con:
        r = con.execute("SELECT * FROM titles WHERE id=? AND published=1", (title_id,)).fetchone()
        if not r or not _has_verified_streaming_rights(con, title_id):
            raise HTTPException(404, "Conteúdo não encontrado.")
        item = title_dict(r)
        item["episodes"] = []
        for e in con.execute("SELECT * FROM episodes WHERE title_id=? ORDER BY episode_number", (title_id,)).fetchall():
            ep = title_dict(e)
            ep.update(episode_track_metadata(e["media_file"], e["audio_tracks_json"], e["subtitle_tracks_json"]))
            item["episodes"].append(ep)
        return item

@app.get("/api/episodes/{episode_id}/play")
def play_episode(episode_id: int):
    with db() as con:
        row = con.execute("""SELECT e.*,t.published FROM episodes e JOIN titles t ON t.id=e.title_id WHERE e.id=?""", (episode_id,)).fetchone()
    if not row or not row["published"]:
        raise HTTPException(404, "Episódio não encontrado.")
    with db() as con:
        if not _has_verified_streaming_rights(con, row["title_id"]):
            raise HTTPException(404, "Episódio não encontrado.")
    if row["playback_type"] == "external":
        if row["media_url"] != "https://www.justwatch.com/br/serie/z-nation":
            raise HTTPException(404, "Link externo não autorizado.")
        return {"type":"external", "url":row["media_url"], "audio_tracks":[], "subtitle_tracks":[]}
    if row["playback_type"] == "remote":
        from urllib.parse import urlparse
        parsed = urlparse(row["media_url"] or "")
        if not is_allowed_remote_url(row["media_url"]):
            raise HTTPException(404, "Fonte externa não autorizada para reprodução interna.")
        return {"type":"remote", "url":row["media_url"], "audio_tracks":[], "subtitle_tracks":[]}
    if row["playback_type"] == "youtube":
        from urllib.parse import urlparse
        parsed = urlparse(row["media_url"] or "")
        if parsed.scheme != "https" or parsed.hostname != "www.youtube-nocookie.com" or not parsed.path.startswith("/embed/"):
            raise HTTPException(404, "Incorporação oficial indisponível.")
        return {"type":"youtube", "url":row["media_url"], "audio_tracks":[], "subtitle_tracks":[]}
    if row["playback_type"] == "vimeo":
        from urllib.parse import urlparse
        parsed = urlparse(row["media_url"] or "")
        if parsed.scheme != "https" or parsed.hostname != "player.vimeo.com" or not parsed.path.startswith("/video/"):
            raise HTTPException(404, "Incorporação Vimeo indisponível.")
        return {"type":"vimeo", "url":row["media_url"], "audio_tracks":[], "subtitle_tracks":[]}
    if row["playback_type"] != "file" or not row["media_file"]:
        raise HTTPException(404, "Este conteúdo não está disponível no player da VibePlay.")
    path = (MEDIA / row["media_file"]).resolve()
    if MEDIA.resolve() not in path.parents or not path.exists(): raise HTTPException(404, "Arquivo de mídia indisponível.")
    tracks = episode_track_metadata(row["media_file"], row["audio_tracks_json"], row["subtitle_tracks_json"])
    if path.suffix == ".m3u8":
        return {"type":"hls", "url":f"/media/{row['media_file']}", **tracks}
    return {"type":"file", "url":f"/media/{row['media_file']}", **tracks}

def _assert_publish_rights(con, title_id: int):
    if not _has_verified_streaming_rights(con, title_id):
        raise HTTPException(
            409,
            "Para publicar, registre e verifique a licença, a fonte autorizada, os territórios, a validade e a permissão de streaming."
        )

@app.get("/api/admin/rights", dependencies=[Depends(require_admin)])
def admin_rights():
    with db() as con:
        rows = con.execute("SELECT t.id AS title_id,t.title,r.license_type,r.source_url,r.territories,r.valid_until,r.streaming_allowed,r.commercial_use,r.music_cleared,r.dubbing_cleared,r.subtitles_cleared,r.artwork_cleared,r.verification_status,r.verified_at,r.notes FROM titles t LEFT JOIN content_rights r ON r.title_id=t.id ORDER BY t.id DESC LIMIT 500").fetchall()
    return [dict(r) for r in rows]

@app.put("/api/admin/titles/{title_id}/rights", dependencies=[Depends(require_admin)])
def save_title_rights(title_id: int, data: RightsIn):
    if data.source_url and not data.source_url.startswith("https://"):
        raise HTTPException(400, "A fonte da licença deve usar HTTPS.")
    if data.verification_status == "verified" and (not data.streaming_allowed or not data.source_url or not data.territories):
        raise HTTPException(400, "Para marcar como verificado, informe a fonte, os territórios e a autorização de streaming.")
    verified_at = datetime.now(timezone.utc).isoformat() if data.verification_status == "verified" else ""
    with db() as con:
        if not con.execute("SELECT id FROM titles WHERE id=?", (title_id,)).fetchone():
            raise HTTPException(404, "Conteúdo não encontrado.")
        con.execute("INSERT INTO content_rights(title_id,license_type,source_url,territories,valid_until,streaming_allowed,commercial_use,music_cleared,dubbing_cleared,subtitles_cleared,artwork_cleared,verification_status,verified_at,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(title_id) DO UPDATE SET license_type=excluded.license_type,source_url=excluded.source_url,territories=excluded.territories,valid_until=excluded.valid_until,streaming_allowed=excluded.streaming_allowed,commercial_use=excluded.commercial_use,music_cleared=excluded.music_cleared,dubbing_cleared=excluded.dubbing_cleared,subtitles_cleared=excluded.subtitles_cleared,artwork_cleared=excluded.artwork_cleared,verification_status=excluded.verification_status,verified_at=excluded.verified_at,notes=excluded.notes",
            (title_id,data.license_type,data.source_url,data.territories,data.valid_until,int(data.streaming_allowed),int(data.commercial_use),int(data.music_cleared),int(data.dubbing_cleared),int(data.subtitles_cleared),int(data.artwork_cleared),data.verification_status,verified_at,data.notes))
    return {"title_id":title_id,"verification_status":data.verification_status,"message":"Registro de direitos atualizado."}

@app.post("/api/admin/titles/{title_id}/publish", dependencies=[Depends(require_admin)])
def publish_title(title_id: int):
    with db() as con:
        _assert_publish_rights(con, title_id)
        cur = con.execute("UPDATE titles SET published=1 WHERE id=?", (title_id,))
        if not cur.rowcount: raise HTTPException(404, "Conteúdo não encontrado.")
    return {"published":True,"message":"Conteúdo publicado após verificação de direitos."}

@app.post("/api/admin/titles", dependencies=[Depends(require_admin)])
def create_title(data: TitleIn):
    now = datetime.now(timezone.utc).isoformat()
    with db() as con:
        if data.published:
            raise HTTPException(409, "Crie o conteúdo como rascunho, registre os direitos e só então publique.")
        cur = con.execute("INSERT INTO titles(title,synopsis,category,genre,kind,poster_url,published,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (data.title,data.synopsis,data.category,data.genre,data.kind,data.poster_url,int(data.published),now))
        return {"id":cur.lastrowid, "message":"Conteúdo criado."}

@app.patch("/api/admin/titles/{title_id}", dependencies=[Depends(require_admin)])
def update_title(title_id: int, data: TitleIn):
    with db() as con:
        if data.published:
            _assert_publish_rights(con, title_id)
        cur = con.execute("UPDATE titles SET title=?,synopsis=?,category=?,genre=?,kind=?,poster_url=?,published=? WHERE id=?",
            (data.title,data.synopsis,data.category,data.genre,data.kind,data.poster_url,int(data.published),title_id))
        if cur.rowcount == 0: raise HTTPException(404, "Conteúdo não encontrado.")
        return {"message":"Conteúdo atualizado."}

@app.post("/api/admin/titles/{title_id}/episodes", dependencies=[Depends(require_admin)])
def create_episode(title_id: int, data: EpisodeIn):
    now = datetime.now(timezone.utc).isoformat()
    with db() as con:
        if not con.execute("SELECT id FROM titles WHERE id=?", (title_id,)).fetchone():
            raise HTTPException(404, "Série ou conteúdo não encontrado.")
        cur = con.execute("INSERT INTO episodes(title_id,title,synopsis,episode_number,created_at) VALUES(?,?,?,?,?)",
            (title_id,data.title,data.synopsis,data.episode_number,now))
        return {"id":cur.lastrowid, "message":"Episódio criado. Agora envie um arquivo ou associe um link externo."}

@app.patch("/api/admin/episodes/{episode_id}/source", dependencies=[Depends(require_admin)])
def set_episode_source(episode_id: int, data: EpisodeSourceIn):
    source_type, source_url = classify_source(data.source_url)
    with db() as con:
        cur = con.execute("UPDATE episodes SET media_url=?,media_file='',playback_type=? WHERE id=?", (source_url,source_type,episode_id))
        if cur.rowcount == 0: raise HTTPException(404, "Episódio não encontrado.")
    return {"message":"Link de vídeo associado ao episódio.", "playback_type":source_type}

@app.patch("/api/admin/episodes/{episode_id}/tracks", dependencies=[Depends(require_admin)])
def set_episode_tracks(episode_id: int, data: EpisodeTracksIn):
    tracks = data.audio_tracks + data.subtitle_tracks
    for track in tracks:
        if not (track.url.startswith("/media/") or track.url.startswith("https://")):
            raise HTTPException(400, "Cada faixa deve usar um caminho /media/ ou uma URL HTTPS.")
    with db() as con:
        cur = con.execute("UPDATE episodes SET audio_tracks_json=?,subtitle_tracks_json=? WHERE id=?",
            (json.dumps([x.model_dump() for x in data.audio_tracks], ensure_ascii=False),
             json.dumps([x.model_dump() for x in data.subtitle_tracks], ensure_ascii=False), episode_id))
        if cur.rowcount == 0: raise HTTPException(404, "Episódio não encontrado.")
    return {"message":"Faixas de áudio e legenda atualizadas."}

@app.post("/api/admin/episodes/{episode_id}/upload", dependencies=[Depends(require_admin)])
async def upload_episode(episode_id: int, file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".mp4", ".webm", ".mov", ".m4v"}:
        raise HTTPException(415, "Formato não aceito. Envie MP4, WebM, MOV ou M4V.")
    with db() as con:
        ep = con.execute("SELECT id FROM episodes WHERE id=?", (episode_id,)).fetchone()
    if not ep: raise HTTPException(404, "Episódio não encontrado.")
    safe_name = f"episode_{episode_id}_{secrets.token_hex(8)}{ext}"
    target = MEDIA / safe_name
    size = 0
    try:
        with target.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(413, f"Arquivo excede o limite de {MAX_UPLOAD_MB} MB.")
                out.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    playback_type = "file"
    media_file = safe_name
    ffmpeg_bin = shutil.which(FFMPEG)
    if ffmpeg_bin:
        hls_dir = MEDIA / f"episode_{episode_id}_{secrets.token_hex(5)}"
        hls_dir.mkdir()
        playlist = hls_dir / "index.m3u8"
        cmd = [ffmpeg_bin, "-y", "-i", str(target), "-c:v", "libx264", "-preset", "veryfast",
               "-c:a", "aac", "-b:a", "128k", "-f", "hls", "-hls_time", "6",
               "-hls_playlist_type", "vod", "-hls_segment_filename", str(hls_dir / "seg_%03d.ts"), str(playlist)]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if proc.returncode == 0:
            media_file = f"{hls_dir.name}/index.m3u8"
            playback_type = "hls"
            target.unlink(missing_ok=True)
        else:
            shutil.rmtree(hls_dir, ignore_errors=True)
    with db() as con:
        con.execute("UPDATE episodes SET media_file=?,media_url='',playback_type=? WHERE id=?", (media_file,playback_type,episode_id))
    return {"message":"Upload concluído.", "playback_type":playback_type, "note":"HLS gerado." if playback_type=="hls" else "MP4 armazenado. Atenção: no Render Free, uploads gravados em disco local podem desaparecer após reinício ou novo deploy. Para catálogo permanente, use armazenamento de mídia externo ou arquivos incluídos no pacote de publicação."}

@app.delete("/api/admin/titles/{title_id}", dependencies=[Depends(require_admin)])
def delete_title(title_id: int):
    with db() as con:
        eps = con.execute("SELECT media_file FROM episodes WHERE title_id=?", (title_id,)).fetchall()
        cur = con.execute("DELETE FROM titles WHERE id=?", (title_id,))
    for ep in eps:
        if ep["media_file"]:
            path = (MEDIA / ep["media_file"]).resolve()
            if MEDIA.resolve() in path.parents and path.is_file(): path.unlink(missing_ok=True)
            elif MEDIA.resolve() in path.parents and path.is_dir(): shutil.rmtree(path, ignore_errors=True)
    if cur.rowcount == 0: raise HTTPException(404, "Conteúdo não encontrado.")
    return {"message":"Conteúdo e episódios removidos."}


# ---------------- VibePlay 4.0: contas e comunidade ----------------
class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=24, pattern=r"^[A-Za-z0-9_.-]+$")
    display_name: str = Field(min_length=2, max_length=40)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=10, max_length=128)
    accept_terms: bool = False

class LoginIn(BaseModel):
    login: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=128)

class ProfileIn(BaseModel):
    display_name: str = Field(min_length=2, max_length=40)
    bio: str = Field(default="", max_length=240)

class PostIn(BaseModel):
    body: str = Field(min_length=1, max_length=1200)

class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=500)

class ReportIn(BaseModel):
    reason: str = Field(min_length=5, max_length=300)
    post_id: Optional[int] = None
    comment_id: Optional[int] = None

class ProgressIn(BaseModel):
    episode_id: int = Field(ge=1)
    position: float = Field(ge=0, le=10000000)
    duration: float = Field(default=0, ge=0, le=10000000)

class WatchlistIn(BaseModel):
    title_ids: List[int] = Field(default_factory=list, max_length=500)


def _pw_hash(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + "$" + digest.hex()

def _pw_verify(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 310000).hex()
        return hmac.compare_digest(check, digest_hex)
    except Exception:
        return False

def _notify(con, recipient_id: int, actor_id: int, kind: str, entity_id: int, message: str):
    if recipient_id and recipient_id != actor_id:
        con.execute("INSERT INTO notifications(user_id,actor_id,kind,entity_id,message,created_at) VALUES(?,?,?,?,?,?)",
                    (recipient_id, actor_id, kind, entity_id, message[:240], datetime.now(timezone.utc).isoformat()))

def _current_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Entre na sua conta para continuar.")
    token = authorization[7:].strip()
    if len(token) < 32: raise HTTPException(401, "Sessão inválida.")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with db() as con:
        row = con.execute("SELECT u.id,u.username,u.display_name,u.email,u.bio FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>? AND u.is_active=1", (token_hash,int(time.time()))).fetchone()
    if not row: raise HTTPException(401, "Sessão expirada. Entre novamente.")
    return dict(row)

def _public_user(row):
    return {"id":row["id"],"username":row["username"],"display_name":row["display_name"],"bio":row["bio"]}

@app.post("/api/auth/register")
def register(data: RegisterIn):
    username = data.username.strip()
    display_name = data.display_name.strip()
    email = data.email.strip().lower()
    if not data.accept_terms:
        raise HTTPException(400, "É necessário aceitar os Termos de Uso e a Política de Privacidade.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", username):
        raise HTTPException(400, "O nome de usuário deve ter de 3 a 24 caracteres: letras, números, ponto, hífen ou sublinhado.")
    if len(display_name) < 2 or len(display_name) > 40:
        raise HTTPException(400, "O nome de exibição deve ter de 2 a 40 caracteres.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(400, "Informe um e-mail válido.")
    now = datetime.now(timezone.utc).isoformat()
    try:
        with db() as con:
            cur = con.execute(
                "INSERT INTO users(username,display_name,email,password_hash,created_at) VALUES(?,?,?,?,?)",
                (username, display_name, email, _pw_hash(data.password), now)
            )
            uid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Este nome de usuário ou e-mail já está cadastrado.")
    token = secrets.token_urlsafe(40)
    exp = int(time.time()) + 60 * 60 * 24 * 30
    with db() as con:
        con.execute(
            "INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",
            (hashlib.sha256(token.encode()).hexdigest(), uid, exp, now)
        )
    return {"token": token, "expires_at": exp,
            "user": {"id": uid, "username": username, "display_name": display_name, "bio": ""}}

@app.post("/api/auth/login")
def login(data: LoginIn):
    now_ts=int(time.time()); key=hashlib.sha256(data.login.strip().lower().encode()).hexdigest()
    with db() as con:
        attempt=con.execute("SELECT * FROM login_attempts WHERE login_key=?",(key,)).fetchone()
        if attempt and attempt["blocked_until"]>now_ts:
            raise HTTPException(429,"Muitas tentativas. Aguarde alguns minutos antes de tentar novamente.")
        row=con.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE OR email=? COLLATE NOCASE",(data.login.strip(),data.login.strip())).fetchone()
    if not row or not _pw_verify(data.password,row["password_hash"]):
        with db() as con:
            old=con.execute("SELECT * FROM login_attempts WHERE login_key=?",(key,)).fetchone()
            if not old or now_ts-old["window_started"]>900:
                con.execute("INSERT INTO login_attempts(login_key,attempts,window_started,blocked_until) VALUES(?,?,?,0) ON CONFLICT(login_key) DO UPDATE SET attempts=1,window_started=excluded.window_started,blocked_until=0",(key,1,now_ts))
            else:
                attempts=old["attempts"]+1; blocked=now_ts+900 if attempts>=8 else 0
                con.execute("UPDATE login_attempts SET attempts=?,blocked_until=? WHERE login_key=?",(attempts,blocked,key))
        raise HTTPException(401,"Usuário/e-mail ou senha incorretos.")
    if not row["is_active"]: raise HTTPException(403,"Esta conta está desativada.")
    token=secrets.token_urlsafe(40); now=datetime.now(timezone.utc).isoformat(); exp=int(time.time())+60*60*24*30
    with db() as con:
        con.execute("DELETE FROM login_attempts WHERE login_key=?",(key,))
        con.execute("INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),row["id"],exp,now))
    return {"token":token,"expires_at":exp,"user":_public_user(row)}

@app.post("/api/auth/logout")
def logout(user=Depends(_current_user), authorization: Optional[str]=Header(default=None)):
    token=authorization[7:].strip()
    with db() as con: con.execute("DELETE FROM sessions WHERE token_hash=?",(hashlib.sha256(token.encode()).hexdigest(),))
    return {"message":"Sessão encerrada."}

@app.get("/api/me")
def me(user=Depends(_current_user)):
    return {"user":user}

@app.patch("/api/me/profile")
def update_profile(data: ProfileIn, user=Depends(_current_user)):
    with db() as con: con.execute("UPDATE users SET display_name=?,bio=? WHERE id=?",(data.display_name.strip(),data.bio.strip(),user["id"]))
    return {"message":"Perfil atualizado."}

@app.get("/api/me/notifications")
def my_notifications(limit: int = 30, user=Depends(_current_user)):
    limit = max(1, min(limit, 100))
    with db() as con:
        rows = con.execute("SELECT n.id,n.kind,n.entity_id,n.message,n.created_at,n.read_at,u.username AS actor_username,u.display_name AS actor_display_name FROM notifications n LEFT JOIN users u ON u.id=n.actor_id WHERE n.user_id=? ORDER BY n.id DESC LIMIT ?", (user["id"], limit)).fetchall()
        unread = con.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND read_at=''", (user["id"],)).fetchone()[0]
    return {"items":[dict(r) for r in rows],"unread":unread}

@app.post("/api/me/notifications/{notification_id}/read")
def read_notification(notification_id: int, user=Depends(_current_user)):
    with db() as con:
        cur = con.execute("UPDATE notifications SET read_at=? WHERE id=? AND user_id=? AND read_at=''", (datetime.now(timezone.utc).isoformat(), notification_id, user["id"]))
    return {"updated":bool(cur.rowcount)}

@app.post("/api/me/notifications/read-all")
def read_all_notifications(user=Depends(_current_user)):
    with db() as con:
        cur = con.execute("UPDATE notifications SET read_at=? WHERE user_id=? AND read_at=''", (datetime.now(timezone.utc).isoformat(), user["id"]))
    return {"updated":cur.rowcount}

@app.get("/api/users/{username}")
def public_profile(username: str, viewer=Depends(_current_user)):
    with db() as con:
        row=con.execute("SELECT id,username,display_name,bio,created_at FROM users WHERE username=? COLLATE NOCASE AND is_active=1",(username,)).fetchone()
        if not row: raise HTTPException(404,"Perfil não encontrado.")
        counts=con.execute("SELECT (SELECT COUNT(*) FROM follows WHERE followed_id=?),(SELECT COUNT(*) FROM follows WHERE follower_id=?),(SELECT COUNT(*) FROM posts WHERE user_id=? AND is_hidden=0)",(row["id"],row["id"],row["id"])).fetchone()
        following=con.execute("SELECT 1 FROM follows WHERE follower_id=? AND followed_id=?",(viewer["id"],row["id"])).fetchone()
        posts=con.execute("SELECT p.id,p.body,p.created_at,(SELECT COUNT(*) FROM post_likes l WHERE l.post_id=p.id) likes,(SELECT COUNT(*) FROM post_comments c WHERE c.post_id=p.id AND c.is_hidden=0) comments FROM posts p WHERE p.user_id=? AND p.is_hidden=0 ORDER BY p.id DESC LIMIT 30",(row["id"],)).fetchall()
    return {"user":_public_user(row),"followers":counts[0],"following":counts[1],"posts_count":counts[2],"is_following":bool(following),"posts":[dict(x) for x in posts]}

@app.post("/api/community/posts")
def create_post(data: PostIn, user=Depends(_current_user)):
    body=data.body.strip()
    if not body: raise HTTPException(400,"Escreva algo antes de publicar.")
    now=datetime.now(timezone.utc).isoformat()
    with db() as con:
        cur=con.execute("INSERT INTO posts(user_id,body,created_at) VALUES(?,?,?)",(user["id"],body,now))
        pid=cur.lastrowid
    return {"id":pid,"message":"Publicação criada.","created_at":now}

@app.get("/api/community/feed")
def community_feed(limit: int=30, offset: int=0, user=Depends(_current_user)):
    limit=max(1,min(limit,50)); offset=max(0,offset)
    with db() as con:
        rows=con.execute("SELECT p.id,p.body,p.created_at,u.username,u.display_name,(SELECT COUNT(*) FROM post_likes l WHERE l.post_id=p.id) likes,(SELECT COUNT(*) FROM post_comments c WHERE c.post_id=p.id AND c.is_hidden=0) comments,EXISTS(SELECT 1 FROM post_likes l WHERE l.post_id=p.id AND l.user_id=?) liked FROM posts p JOIN users u ON u.id=p.user_id WHERE p.is_hidden=0 AND u.is_active=1 ORDER BY p.id DESC LIMIT ? OFFSET ?",(user["id"],limit,offset)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/community/posts/{post_id}/like")
def toggle_like(post_id: int, user=Depends(_current_user)):
    with db() as con:
        post = con.execute("SELECT user_id FROM posts WHERE id=? AND is_hidden=0",(post_id,)).fetchone()
        if not post: raise HTTPException(404,"Publicação não encontrada.")
        exists=con.execute("SELECT 1 FROM post_likes WHERE user_id=? AND post_id=?",(user["id"],post_id)).fetchone()
        if exists: con.execute("DELETE FROM post_likes WHERE user_id=? AND post_id=?",(user["id"],post_id)); liked=False
        else:
            con.execute("INSERT INTO post_likes(user_id,post_id,created_at) VALUES(?,?,?)",(user["id"],post_id,datetime.now(timezone.utc).isoformat())); liked=True
            _notify(con, post["user_id"], user["id"], "post_like", post_id, "curtiu sua publicação.")
        count=con.execute("SELECT COUNT(*) FROM post_likes WHERE post_id=?",(post_id,)).fetchone()[0]
    return {"liked":liked,"likes":count}

@app.get("/api/community/posts/{post_id}/comments")
def list_comments(post_id: int, user=Depends(_current_user)):
    with db() as con:
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM post_comments c JOIN users u ON u.id=c.user_id WHERE c.post_id=? AND c.is_hidden=0 ORDER BY c.id ASC LIMIT 100",(post_id,)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/community/posts/{post_id}/comments")
def add_comment(post_id: int, data: CommentIn, user=Depends(_current_user)):
    body=data.body.strip()
    if not body: raise HTTPException(400,"Comentário vazio.")
    now=datetime.now(timezone.utc).isoformat()
    with db() as con:
        post = con.execute("SELECT user_id FROM posts WHERE id=? AND is_hidden=0",(post_id,)).fetchone()
        if not post: raise HTTPException(404,"Publicação não encontrada.")
        cur=con.execute("INSERT INTO post_comments(post_id,user_id,body,created_at) VALUES(?,?,?,?)",(post_id,user["id"],body,now))
        _notify(con, post["user_id"], user["id"], "post_comment", post_id, "comentou sua publicação.")
    return {"id":cur.lastrowid,"message":"Comentário publicado."}

@app.post("/api/community/follow/{username}")
def toggle_follow(username: str, user=Depends(_current_user)):
    with db() as con:
        target=con.execute("SELECT id FROM users WHERE username=? COLLATE NOCASE AND is_active=1",(username,)).fetchone()
        if not target: raise HTTPException(404,"Usuário não encontrado.")
        if target["id"]==user["id"]: raise HTTPException(400,"Você não pode seguir a si mesmo.")
        exists=con.execute("SELECT 1 FROM follows WHERE follower_id=? AND followed_id=?",(user["id"],target["id"])).fetchone()
        if exists: con.execute("DELETE FROM follows WHERE follower_id=? AND followed_id=?",(user["id"],target["id"])); following=False
        else:
            con.execute("INSERT INTO follows(follower_id,followed_id,created_at) VALUES(?,?,?)",(user["id"],target["id"],datetime.now(timezone.utc).isoformat())); following=True
            _notify(con, target["id"], user["id"], "follow", user["id"], "começou a seguir você.")
    return {"following":following}

@app.post("/api/community/reports")
def report_content(data: ReportIn, user=Depends(_current_user)):
    if bool(data.post_id)==bool(data.comment_id): raise HTTPException(400,"Informe uma publicação ou um comentário para denunciar.")
    with db() as con:
        if data.post_id and not con.execute("SELECT id FROM posts WHERE id=?",(data.post_id,)).fetchone(): raise HTTPException(404,"Publicação não encontrada.")
        if data.comment_id and not con.execute("SELECT id FROM post_comments WHERE id=?",(data.comment_id,)).fetchone(): raise HTTPException(404,"Comentário não encontrado.")
        con.execute("INSERT INTO reports(reporter_id,post_id,comment_id,reason,created_at) VALUES(?,?,?,?,?)",(user["id"],data.post_id,data.comment_id,data.reason.strip(),datetime.now(timezone.utc).isoformat()))
    return {"message":"Denúncia recebida para análise."}

@app.get("/api/me/watchlist")
def get_watchlist(user=Depends(_current_user)):
    with db() as con:
        rows=con.execute("SELECT title_id FROM user_watchlist WHERE user_id=? ORDER BY created_at DESC",(user["id"],)).fetchall()
    return {"title_ids":[r[0] for r in rows]}

@app.put("/api/me/watchlist")
def put_watchlist(data: WatchlistIn, user=Depends(_current_user)):
    ids=list(dict.fromkeys(int(x) for x in data.title_ids))
    with db() as con:
        valid={r[0] for r in con.execute("SELECT id FROM titles WHERE published=1 AND id IN (%s)" % (','.join('?'*len(ids)) if ids else 'NULL'),ids).fetchall()}
        con.execute("DELETE FROM user_watchlist WHERE user_id=?",(user["id"],))
        now=datetime.now(timezone.utc).isoformat()
        con.executemany("INSERT INTO user_watchlist(user_id,title_id,created_at) VALUES(?,?,?)",[(user["id"],i,now) for i in ids if i in valid])
    return {"saved":len(valid)}

@app.get("/api/me/progress")
def get_progress(user=Depends(_current_user)):
    with db() as con:
        rows=con.execute("SELECT episode_id,position,duration,updated_at FROM watch_progress WHERE user_id=? ORDER BY updated_at DESC LIMIT 100",(user["id"],)).fetchall()
    return [dict(r) for r in rows]

@app.put("/api/me/progress")
def put_progress(data: ProgressIn, user=Depends(_current_user)):
    with db() as con:
        ep=con.execute("SELECT e.id FROM episodes e JOIN titles t ON t.id=e.title_id WHERE e.id=? AND t.published=1",(data.episode_id,)).fetchone()
        if not ep: raise HTTPException(404,"Episódio não encontrado.")
        now=datetime.now(timezone.utc).isoformat()
        con.execute("INSERT INTO watch_progress(user_id,episode_id,position,duration,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(user_id,episode_id) DO UPDATE SET position=excluded.position,duration=excluded.duration,updated_at=excluded.updated_at",(user["id"],data.episode_id,data.position,data.duration,now))
    return {"message":"Progresso sincronizado."}

@app.get("/api/admin/moderation", dependencies=[Depends(require_admin)])
def moderation_queue():
    with db() as con:
        reports=con.execute("SELECT r.*,u.username,p.body post_body,c.body comment_body FROM reports r JOIN users u ON u.id=r.reporter_id LEFT JOIN posts p ON p.id=r.post_id LEFT JOIN post_comments c ON c.id=r.comment_id WHERE r.status='open' ORDER BY r.id DESC LIMIT 200").fetchall()
        posts=con.execute("SELECT p.id,p.body,p.created_at,u.username FROM posts p JOIN users u ON u.id=p.user_id WHERE p.is_hidden=0 ORDER BY p.id DESC LIMIT 100").fetchall()
        users=con.execute("SELECT id,username,display_name,email,is_active,created_at FROM users ORDER BY id DESC LIMIT 100").fetchall()
    return {"reports":[dict(x) for x in reports],"posts":[dict(x) for x in posts],"users":[dict(x) for x in users]}

@app.post("/api/admin/moderation/reports/{report_id}/resolve", dependencies=[Depends(require_admin)])
def resolve_report(report_id: int):
    with db() as con:
        cur=con.execute("UPDATE reports SET status='resolved' WHERE id=?",(report_id,))
        if not cur.rowcount: raise HTTPException(404,"Denúncia não encontrada.")
    return {"message":"Denúncia resolvida."}

@app.post("/api/admin/moderation/posts/{post_id}/hide", dependencies=[Depends(require_admin)])
def hide_post(post_id: int):
    with db() as con:
        cur=con.execute("UPDATE posts SET is_hidden=1 WHERE id=?",(post_id,))
        if not cur.rowcount: raise HTTPException(404,"Publicação não encontrada.")
    return {"message":"Publicação ocultada."}

@app.post("/api/admin/moderation/comments/{comment_id}/hide", dependencies=[Depends(require_admin)])
def hide_comment(comment_id: int):
    with db() as con:
        cur=con.execute("UPDATE post_comments SET is_hidden=1 WHERE id=?",(comment_id,))
        if not cur.rowcount: raise HTTPException(404,"Comentário não encontrado.")
    return {"message":"Comentário ocultado."}

@app.get("/api/admin/analytics", dependencies=[Depends(require_admin)])
def analytics():
    with db() as con:
        return {"users":con.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "posts":con.execute("SELECT COUNT(*) FROM posts WHERE is_hidden=0").fetchone()[0],
                "comments":con.execute("SELECT COUNT(*) FROM post_comments WHERE is_hidden=0").fetchone()[0],
                "open_reports":con.execute("SELECT COUNT(*) FROM reports WHERE status='open'").fetchone()[0],
                "titles":con.execute("SELECT COUNT(*) FROM titles WHERE published=1").fetchone()[0],
                "episodes":con.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]}


# ---------------- VibePlay 7.0: estúdio de criadores e lives ----------------
class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)
class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)

class CreatorVideoMeta(BaseModel):
    title: str = Field(min_length=3, max_length=90)
    description: str = Field(default="", max_length=1200)
class CreatorCommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=500)
class LiveScheduleIn(BaseModel):
    title: str = Field(min_length=3, max_length=90)
    description: str = Field(default="", max_length=500)
    scheduled_at: str

@app.patch("/api/me/password")
def change_password(data:PasswordChangeIn,user=Depends(_current_user),authorization:Optional[str]=Header(default=None)):
    with db() as con:
        row=con.execute("SELECT password_hash FROM users WHERE id=?",(user['id'],)).fetchone()
        if not row or not _pw_verify(data.current_password,row['password_hash']): raise HTTPException(401,"Senha atual incorreta.")
        con.execute("UPDATE users SET password_hash=? WHERE id=?",(_pw_hash(data.new_password),user['id']))
        con.execute("DELETE FROM sessions WHERE user_id=?",(user['id'],))
    return {"message":"Senha alterada. Entre novamente com a nova senha."}

@app.get("/api/me/export")
def export_account(user=Depends(_current_user)):
    uid=user["id"]
    with db() as con:
        profile=con.execute("SELECT username,display_name,email,bio,created_at FROM users WHERE id=?",(uid,)).fetchone()
        posts=con.execute("SELECT id,body,created_at FROM posts WHERE user_id=? ORDER BY id",(uid,)).fetchall()
        comments=con.execute("SELECT id,post_id,body,created_at FROM post_comments WHERE user_id=? ORDER BY id",(uid,)).fetchall()
        creator_comments=con.execute("SELECT id,video_id,body,created_at FROM creator_video_comments WHERE user_id=? ORDER BY id",(uid,)).fetchall()
        videos=con.execute("SELECT id,title,description,status,views,created_at FROM creator_videos WHERE user_id=? ORDER BY id",(uid,)).fetchall()
        follows=con.execute("SELECT u.username,f.created_at FROM follows f JOIN users u ON u.id=f.followed_id WHERE f.follower_id=?",(uid,)).fetchall()
        followers=con.execute("SELECT u.username,f.created_at FROM follows f JOIN users u ON u.id=f.follower_id WHERE f.followed_id=?",(uid,)).fetchall()
        post_likes=con.execute("SELECT post_id,created_at FROM post_likes WHERE user_id=? ORDER BY post_id",(uid,)).fetchall()
        creator_likes=con.execute("SELECT video_id,created_at FROM creator_video_likes WHERE user_id=? ORDER BY video_id",(uid,)).fetchall()
        reports=con.execute("SELECT id,post_id,comment_id,reason,created_at,status FROM reports WHERE reporter_id=? ORDER BY id",(uid,)).fetchall()
        creator_reports=con.execute("SELECT id,video_id,reason,created_at,status FROM creator_video_reports WHERE reporter_id=? ORDER BY id",(uid,)).fetchall()
        live_events=con.execute("SELECT id,title,description,scheduled_at,status,created_at FROM creator_live_events WHERE user_id=? ORDER BY id",(uid,)).fetchall()
        notifications=con.execute("SELECT id,actor_id,kind,entity_id,message,created_at,read_at FROM notifications WHERE user_id=? OR actor_id=? ORDER BY id",(uid,uid)).fetchall()
        watchlist=con.execute("SELECT title_id FROM user_watchlist WHERE user_id=?",(uid,)).fetchall()
        progress=con.execute("SELECT episode_id,position,duration,updated_at FROM watch_progress WHERE user_id=?",(uid,)).fetchall()
    return {
        "profile":dict(profile),
        "posts":[dict(x) for x in posts],
        "comments":[dict(x) for x in comments],
        "creator_video_comments":[dict(x) for x in creator_comments],
        "creator_videos":[dict(x) for x in videos],
        "following":[dict(x) for x in follows],
        "followers":[dict(x) for x in followers],
        "post_likes":[dict(x) for x in post_likes],
        "creator_video_likes":[dict(x) for x in creator_likes],
        "reports":[dict(x) for x in reports],
        "creator_video_reports":[dict(x) for x in creator_reports],
        "live_events":[dict(x) for x in live_events],
        "notifications":[dict(x) for x in notifications],
        "watchlist":[x[0] for x in watchlist],
        "watch_progress":[dict(x) for x in progress],
    }

@app.delete("/api/me")
def delete_account(data:DeleteAccountIn,user=Depends(_current_user)):
    with db() as con:
        row=con.execute("SELECT password_hash FROM users WHERE id=?",(user['id'],)).fetchone()
        if not row or not _pw_verify(data.password,row['password_hash']): raise HTTPException(401,"Senha incorreta.")
        files=[r[0] for r in con.execute("SELECT file_name FROM creator_videos WHERE user_id=?",(user['id'],)).fetchall()]
        con.execute("DELETE FROM users WHERE id=?",(user['id'],))
    for name in files:
        try: _delete_creator_file(name)
        except Exception: pass
    return {"message":"Conta e dados associados removidos."}

@app.get("/api/creator/dashboard")
def creator_dashboard(user=Depends(_current_user)):
    with db() as con:
        stats=con.execute("SELECT COUNT(*),SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END),SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END),COALESCE(SUM(views),0),COALESCE(SUM(size_bytes),0) FROM creator_videos WHERE user_id=?",(user['id'],)).fetchone()
        likes=con.execute("SELECT COUNT(*) FROM creator_video_likes l JOIN creator_videos v ON v.id=l.video_id WHERE v.user_id=?",(user['id'],)).fetchone()[0]
        comments=con.execute("SELECT COUNT(*) FROM creator_video_comments c JOIN creator_videos v ON v.id=c.video_id WHERE v.user_id=?",(user['id'],)).fetchone()[0]
    used_mb=round((stats[4] or 0)/(1024*1024),1)
    return {"videos":stats[0],"pending":stats[1] or 0,"approved":stats[2] or 0,"views":stats[3] or 0,
            "likes":likes,"comments":comments,"uploads_enabled":CREATOR_UPLOADS_ENABLED and R2_CONFIGURED,
            "upload_limit_mb":CREATOR_MAX_UPLOAD_MB,"storage_used_mb":used_mb,
            "storage_quota_mb":CREATOR_STORAGE_QUOTA_MB,"max_duration_seconds":CREATOR_MAX_VIDEO_SECONDS}

@app.get("/api/creator/videos")
def creator_my_videos(user=Depends(_current_user)):
    with db() as con:
        rows=con.execute("SELECT id,title,description,size_bytes,duration_seconds,status,views,created_at FROM creator_videos WHERE user_id=? ORDER BY id DESC",(user['id'],)).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/creator/videos")
async def creator_upload(title: str = Form(...), description: str = Form(""), file: UploadFile = File(...), user=Depends(_current_user)):
    if not CREATOR_UPLOADS_ENABLED:
        raise HTTPException(503, "Envio desativado até conectar e testar o Cloudflare R2.")
    if not R2_CONFIGURED:
        raise HTTPException(503, "Cloudflare R2 ainda não está configurado. Nenhum vídeo será salvo em armazenamento temporário.")
    title=title.strip(); description=description.strip()
    if len(title)<3 or len(title)>90 or len(description)>1200:
        raise HTTPException(400,"Título ou descrição inválidos.")
    ext=Path(file.filename or '').suffix.lower()
    allowed={'.mp4':'video/mp4','.webm':'video/webm','.mov':'video/quicktime'}
    if ext not in allowed:
        raise HTTPException(415,"Formato não permitido. Envie MP4, WebM ou MOV.")
    with db() as con:
        count=con.execute("SELECT COUNT(*) FROM creator_videos WHERE user_id=? AND status IN ('pending','approved')",(user['id'],)).fetchone()[0]
        pending=con.execute("SELECT COUNT(*) FROM creator_videos WHERE user_id=? AND status='pending'",(user['id'],)).fetchone()[0]
        used=con.execute("SELECT COALESCE(SUM(size_bytes),0) FROM creator_videos WHERE user_id=?",(user['id'],)).fetchone()[0] or 0
    if count>=20 or pending>=3:
        raise HTTPException(429,"Limite de vídeos atingido. Aguarde a análise dos envios pendentes.")
    max_bytes=CREATOR_MAX_UPLOAD_MB*1024*1024
    quota_bytes=CREATOR_STORAGE_QUOTA_MB*1024*1024
    if used >= quota_bytes:
        raise HTTPException(413,f"Seu espaço de {CREATOR_STORAGE_QUOTA_MB} MB já está ocupado. Remova envios antigos para liberar espaço.")
    head=await file.read(32)
    valid=(ext in {'.mp4','.mov'} and len(head)>=12 and head[4:8]==b'ftyp') or (ext=='.webm' and head.startswith(b'\x1aE\xdf\xa3'))
    if not valid:
        raise HTTPException(415,"O arquivo não parece ser um vídeo válido no formato declarado.")
    name=f"{uuid.uuid4().hex}{ext}"; total=len(head); temp_path=None
    try:
        with tempfile.NamedTemporaryFile(prefix="vibeplay-upload-", suffix=ext, delete=False) as out:
            temp_path=Path(out.name); out.write(head)
            while True:
                chunk=await file.read(1024*1024)
                if not chunk: break
                total+=len(chunk)
                if total>max_bytes:
                    raise HTTPException(413,f"O vídeo excede o limite de {CREATOR_MAX_UPLOAD_MB} MB por arquivo.")
                if used+total>quota_bytes:
                    raise HTTPException(413,f"Este envio ultrapassa seu espaço total de {CREATOR_STORAGE_QUOTA_MB} MB.")
                out.write(chunk)
        probe=subprocess.run([FFPROBE,"-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(temp_path)],
                             capture_output=True,text=True,timeout=25,check=False)
        if probe.returncode!=0:
            raise HTTPException(415,"Não foi possível validar a duração deste vídeo. Envie um MP4 ou WebM válido.")
        try: duration=float(probe.stdout.strip())
        except (TypeError,ValueError): raise HTTPException(415,"Não foi possível identificar a duração do vídeo.")
        if duration<=0 or duration>CREATOR_MAX_VIDEO_SECONDS:
            raise HTTPException(413,f"Cada vídeo pode ter no máximo {CREATOR_MAX_VIDEO_SECONDS//60} minutos.")
        stored_name=_store_creator_file(temp_path,f"creator/{name}",allowed[ext])
    except HTTPException:
        raise
    except FileNotFoundError as exc:
        raise HTTPException(503,"Validador de vídeo (ffprobe) indisponível no servidor.") from exc
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(408,"A validação do vídeo demorou demais. Tente um arquivo menor.") from exc
    except Exception as exc:
        raise HTTPException(503,"Falha ao salvar o vídeo no Cloudflare R2. Verifique o bucket e as credenciais.") from exc
    finally:
        if temp_path: temp_path.unlink(missing_ok=True)
        await file.close()
    now=datetime.now(timezone.utc).isoformat()
    try:
        with db() as con:
            cur=con.execute("INSERT INTO creator_videos(user_id,title,description,file_name,mime_type,size_bytes,duration_seconds,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                            (user['id'],title,description,stored_name,allowed[ext],total,int(round(duration)),'pending',now))
    except Exception:
        try: _delete_creator_file(stored_name)
        except Exception: pass
        raise
    return {"id":cur.lastrowid,"status":"pending","duration_seconds":int(round(duration)),
            "message":"Vídeo enviado ao Cloudflare R2. Ele ficará privado até a moderação aprovar."}

@app.delete("/api/creator/videos/{video_id}")
def creator_delete_video(video_id:int,user=Depends(_current_user)):
    with db() as con:
        row=con.execute("SELECT file_name,status FROM creator_videos WHERE id=? AND user_id=?",(video_id,user['id'])).fetchone()
        if not row: raise HTTPException(404,"Vídeo não encontrado.")
        if row['status']=='approved': raise HTTPException(409,"Vídeos aprovados precisam ser retirados pela moderação.")
        con.execute("DELETE FROM creator_videos WHERE id=?",(video_id,))
    try: _delete_creator_file(row['file_name'])
    except Exception: raise HTTPException(503,"O registro foi removido, mas o arquivo não pôde ser excluído do armazenamento.")
    return {"message":"Envio removido."}

@app.get("/api/creator/feed")
def creator_feed(limit:int=30):
    limit=max(1,min(50,limit))
    with db() as con:
        rows=con.execute("SELECT v.id,v.title,v.description,v.duration_seconds,v.views,v.created_at,u.username,u.display_name,(SELECT COUNT(*) FROM creator_video_likes l WHERE l.video_id=v.id) likes,(SELECT COUNT(*) FROM creator_video_comments c WHERE c.video_id=v.id) comments FROM creator_videos v JOIN users u ON u.id=v.user_id WHERE v.status='approved' AND v.file_name LIKE 'r2://%' AND u.is_active=1 ORDER BY v.id DESC LIMIT ?",(limit,)).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/creator/following-feed")
def creator_following_feed(user=Depends(_current_user), limit:int=30):
    limit=max(1,min(50,limit))
    with db() as con:
        rows=con.execute("SELECT v.id,v.title,v.description,v.duration_seconds,v.views,v.created_at,u.username,u.display_name,(SELECT COUNT(*) FROM creator_video_likes l WHERE l.video_id=v.id) likes,(SELECT COUNT(*) FROM creator_video_comments c WHERE c.video_id=v.id) comments FROM creator_videos v JOIN users u ON u.id=v.user_id JOIN follows f ON f.followed_id=u.id WHERE f.follower_id=? AND v.status='approved' AND v.file_name LIKE 'r2://%' ORDER BY v.id DESC LIMIT ?",(user['id'],limit)).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/creator/channels/{username}")
def creator_channel(username:str):
    with db() as con:
        u=con.execute("SELECT id,username,display_name,bio,created_at FROM users WHERE username=? COLLATE NOCASE AND is_active=1",(username,)).fetchone()
        if not u: raise HTTPException(404,"Canal não encontrado.")
        vids=con.execute("SELECT id,title,description,views,created_at FROM creator_videos WHERE user_id=? AND status='approved' AND file_name LIKE 'r2://%' ORDER BY id DESC LIMIT 50",(u['id'],)).fetchall()
    return {"user":dict(u),"videos":[dict(v) for v in vids]}

@app.get("/api/creator/videos/{video_id}/play")
def creator_play_video(video_id:int):
    with db() as con: row=con.execute("SELECT file_name,mime_type FROM creator_videos WHERE id=? AND status='approved'",(video_id,)).fetchone()
    if not row: raise HTTPException(404,"Vídeo indisponível.")
    if not _creator_file_exists(row['file_name']): raise HTTPException(404,"Arquivo não encontrado.")
    with db() as con: con.execute("UPDATE creator_videos SET views=views+1 WHERE id=?",(video_id,))
    if _is_r2_key(row['file_name']):
        return RedirectResponse(_creator_play_url(row['file_name']), status_code=302)
    path=(CREATOR_MEDIA_DIR/row['file_name']).resolve()
    return FileResponse(path,media_type=row['mime_type'],filename=path.name)

@app.post("/api/creator/videos/{video_id}/like")
def creator_like(video_id:int,user=Depends(_current_user)):
    with db() as con:
        video = con.execute("SELECT user_id FROM creator_videos WHERE id=? AND status='approved'",(video_id,)).fetchone()
        if not video: raise HTTPException(404,"Vídeo não encontrado.")
        old=con.execute("SELECT 1 FROM creator_video_likes WHERE user_id=? AND video_id=?",(user['id'],video_id)).fetchone()
        if old: con.execute("DELETE FROM creator_video_likes WHERE user_id=? AND video_id=?",(user['id'],video_id)); liked=False
        else:
            con.execute("INSERT INTO creator_video_likes(user_id,video_id,created_at) VALUES(?,?,?)",(user['id'],video_id,datetime.now(timezone.utc).isoformat())); liked=True
            _notify(con, video["user_id"], user["id"], "creator_video_like", video_id, "curtiu seu vídeo.")
        n=con.execute("SELECT COUNT(*) FROM creator_video_likes WHERE video_id=?",(video_id,)).fetchone()[0]
    return {"liked":liked,"likes":n}

@app.get("/api/creator/videos/{video_id}/comments")
def creator_comments(video_id:int):
    with db() as con:
        video=con.execute("SELECT status FROM creator_videos WHERE id=?",(video_id,)).fetchone()
        if not video or video["status"] != "approved":
            raise HTTPException(404,"Vídeo indisponível.")
        rows=con.execute("SELECT c.id,c.body,c.created_at,u.username,u.display_name FROM creator_video_comments c JOIN users u ON u.id=c.user_id WHERE c.video_id=? ORDER BY c.id LIMIT 100",(video_id,)).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/creator/videos/{video_id}/comments")
def creator_add_comment(video_id:int,data:CreatorCommentIn,user=Depends(_current_user)):
    body=data.body.strip()
    if not body: raise HTTPException(400,"Comentário vazio.")
    with db() as con:
        video = con.execute("SELECT user_id FROM creator_videos WHERE id=? AND status='approved'",(video_id,)).fetchone()
        if not video: raise HTTPException(404,"Vídeo não encontrado.")
        cur=con.execute("INSERT INTO creator_video_comments(user_id,video_id,body,created_at) VALUES(?,?,?,?)",(user['id'],video_id,body,datetime.now(timezone.utc).isoformat()))
        _notify(con, video["user_id"], user["id"], "creator_video_comment", video_id, "comentou seu vídeo.")
    return {"id":cur.lastrowid,"message":"Comentário publicado."}

@app.post("/api/creator/videos/{video_id}/report")
def creator_report(video_id:int,data:CreatorCommentIn,user=Depends(_current_user)):
    with db() as con:
        if not con.execute("SELECT id FROM creator_videos WHERE id=? AND status='approved'",(video_id,)).fetchone(): raise HTTPException(404,"Vídeo não encontrado.")
        con.execute("INSERT INTO creator_video_reports(reporter_id,video_id,reason,created_at) VALUES(?,?,?,?)",(user['id'],video_id,data.body.strip(),datetime.now(timezone.utc).isoformat()))
    return {"message":"Denúncia recebida."}

@app.post("/api/creator/lives")
def creator_schedule_live(data:LiveScheduleIn,user=Depends(_current_user)):
    try: dt=datetime.fromisoformat(data.scheduled_at.replace('Z','+00:00'))
    except ValueError: raise HTTPException(400,"Data e hora inválidas.")
    if dt.tzinfo is None: raise HTTPException(400,"Informe data com fuso horário.")
    if (dt-datetime.now(timezone.utc)).total_seconds()<300: raise HTTPException(400,"Agende com pelo menos cinco minutos de antecedência.")
    with db() as con:
        cur=con.execute("INSERT INTO creator_live_events(user_id,title,description,scheduled_at,created_at) VALUES(?,?,?,?,?)",(user['id'],data.title.strip(),data.description.strip(),dt.astimezone(timezone.utc).isoformat(),datetime.now(timezone.utc).isoformat()))
    return {"id":cur.lastrowid,"status":"scheduled","message":"Live agendada. Para transmitir, configure o provedor de vídeo no servidor."}

@app.get("/api/lives")
def list_lives():
    with db() as con:
        rows=con.execute("SELECT l.id,l.title,l.description,l.scheduled_at,l.status,u.username,u.display_name FROM creator_live_events l JOIN users u ON u.id=l.user_id WHERE l.status IN ('scheduled','live') ORDER BY l.scheduled_at LIMIT 100").fetchall()
    return [dict(r) for r in rows]

def _livekit_token(room:str,user,can_publish:bool,ttl_seconds:int=3600):
    if not LIVEKIT_CONFIGURED: raise HTTPException(503,"Transmissão ao vivo não configurada. O administrador precisa configurar as credenciais LiveKit no servidor.")
    now=int(time.time())
    identity=f"vp-{uuid.uuid4().hex[:16]}"
    claims={"iss":LIVEKIT_API_KEY,"sub":identity,"nbf":now-5,"exp":now+ttl_seconds,"name":str(user.get('display_name') or 'Participante')[:64],"video":{"roomJoin":True,"room":room,"canPublish":bool(can_publish),"canPublishData":bool(can_publish),"canSubscribe":True}}
    return jwt.encode(claims,LIVEKIT_API_SECRET,algorithm="HS256")

@app.post("/api/creator/lives/{live_id}/token")
def creator_live_token(live_id:int,user=Depends(_current_user)):
    with db() as con:
        row=con.execute("SELECT id,user_id,title,scheduled_at,status FROM creator_live_events WHERE id=? AND user_id=?",(live_id,user['id'])).fetchone()
        if not row: raise HTTPException(404,"Live não encontrada.")
        if row['status']=='ended': raise HTTPException(409,"Esta live já foi encerrada.")
        scheduled=datetime.fromisoformat(row['scheduled_at'])
        now=datetime.now(timezone.utc)
        if (scheduled-now).total_seconds()>15*60: raise HTTPException(409,"Você poderá iniciar a live até 15 minutos antes do horário agendado.")
        if (now-scheduled).total_seconds()>6*60*60: raise HTTPException(409,"O horário desta live expirou. Agende outra transmissão.")
        room=f"vibeplay-live-{live_id}"
        token=_livekit_token(room,user,True,6*60*60)
        con.execute("UPDATE creator_live_events SET status='live' WHERE id=?",(live_id,))
    return {"url":LIVEKIT_URL,"token":token,"room":room,"title":row['title']}

@app.post("/api/creator/lives/{live_id}/end")
def creator_end_live(live_id:int,user=Depends(_current_user)):
    with db() as con:
        cur=con.execute("UPDATE creator_live_events SET status='ended' WHERE id=? AND user_id=? AND status='live'",(live_id,user['id']))
        if not cur.rowcount: raise HTTPException(404,"Live ativa não encontrada.")
    return {"message":"Live marcada como encerrada. Participantes conectados podem precisar fechar o player."}

@app.post("/api/lives/{live_id}/token")
def viewer_live_token(live_id:int,user=Depends(_current_user)):
    with db() as con:
        row=con.execute("SELECT id,title,status FROM creator_live_events WHERE id=?",(live_id,)).fetchone()
        if not row or row['status']!='live': raise HTTPException(404,"Esta live não está ao vivo.")
    room=f"vibeplay-live-{live_id}"
    return {"url":LIVEKIT_URL,"token":_livekit_token(room,user,False,3600),"room":room,"title":row['title']}

@app.get("/api/admin/creator/videos",dependencies=[Depends(require_admin)])
def admin_creator_videos():
    with db() as con:
        rows=con.execute("SELECT v.id,v.title,v.description,v.size_bytes,v.status,v.created_at,u.username FROM creator_videos v JOIN users u ON u.id=v.user_id WHERE v.status='pending' ORDER BY v.id").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/admin/creator/videos/{video_id}/review",dependencies=[Depends(require_admin)])
def admin_review_creator_video(video_id:int,approved:bool=Form(...)):
    with db() as con:
        row=con.execute("SELECT file_name FROM creator_videos WHERE id=?",(video_id,)).fetchone()
        if not row: raise HTTPException(404,"Vídeo não encontrado.")
        if approved and not _creator_file_exists(row['file_name']): raise HTTPException(409,"Arquivo ausente no armazenamento; não é possível aprovar.")
        con.execute("UPDATE creator_videos SET status=?,reviewed_at=? WHERE id=?",('approved' if approved else 'rejected',datetime.now(timezone.utc).isoformat(),video_id))
    return {"status":"approved" if approved else "rejected"}

@app.get("/api/admin/creator/reports",dependencies=[Depends(require_admin)])
def admin_creator_reports():
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM creator_video_reports WHERE status='open' ORDER BY id DESC LIMIT 200").fetchall()]

@app.post("/api/admin/creator/reports/{report_id}/resolve",dependencies=[Depends(require_admin)])
def admin_resolve_creator_report(report_id:int):
    with db() as con:
        cur=con.execute("UPDATE creator_video_reports SET status='resolved' WHERE id=?",(report_id,))
        if not cur.rowcount: raise HTTPException(404,"Denúncia não encontrada.")
    return {"message":"Denúncia resolvida."}


@app.get("/media/{media_path:path}")
def serve_published_media(media_path: str):
    relative = Path(media_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise HTTPException(404, "Arquivo de mídia não encontrado.")
    target = (MEDIA / relative).resolve()
    if MEDIA.resolve() not in target.parents or not target.is_file():
        raise HTTPException(404, "Arquivo de mídia não encontrado.")
    requested = Path(media_path)
    with db() as con:
        episodes = con.execute(
            """SELECT e.title_id,e.media_file,e.audio_tracks_json,e.subtitle_tracks_json
               FROM episodes e JOIN titles t ON t.id=e.title_id
               WHERE t.published=1"""
        ).fetchall()
        for episode in episodes:
            stored = Path(str(episode["media_file"] or ""))
            exact_media = bool(episode["media_file"]) and requested == stored
            hls_segment = (
                stored.suffix.lower() == ".m3u8"
                and stored.parent != Path(".")
                and requested.parent == stored.parent
            )
            tracks = episode_track_metadata(
                episode["media_file"],
                episode["audio_tracks_json"],
                episode["subtitle_tracks_json"]
            )
            track_paths = [
                str(track.get("url", "")).split("?", 1)[0]
                for track in (tracks.get("audio_tracks", []) + tracks.get("subtitle_tracks", []))
            ]
            listed_track = f"/media/{media_path}" in track_paths
            if (exact_media or hls_segment or listed_track) and _has_verified_streaming_rights(con, episode["title_id"]):
                return FileResponse(target, headers={"Cache-Control": "private, no-store"})
    raise HTTPException(404, "Arquivo de mídia não encontrado.")



app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.mount("/", StaticFiles(directory=STATIC, html=True), name="site")
