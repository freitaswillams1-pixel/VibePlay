#!/usr/bin/env python3
"""Migra os dados SQLite da VibePlay para um Supabase PostgreSQL vazio.

Uso:
  SUPABASE_DB_URL='postgresql://...' python scripts/migrate_sqlite_to_supabase.py [vibeplay.db]

O script NÃO apaga dados do destino. Ele recusa executar se encontrar qualquer
registro nas tabelas de aplicação do Supabase. Faça backup antes de migrar.
"""
from __future__ import annotations
import os
import sqlite3
import sys
from pathlib import Path

os.environ["VIBEPLAY_SKIP_SEED"] = "true"

try:
    import psycopg
    from psycopg import sql
except ImportError as exc:
    raise SystemExit("Dependência ausente: instale requirements.txt (psycopg[binary]).") from exc

DB_URL = (os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL") or "").strip()
if not DB_URL:
    raise SystemExit("Defina SUPABASE_DB_URL no ambiente. Não coloque a senha no código.")

source_path = Path(sys.argv[1] if len(sys.argv) > 1 else "vibeplay.db").expanduser().resolve()
if not source_path.is_file():
    raise SystemExit(f"Banco SQLite não encontrado: {source_path}")

# Importar o módulo cria o esquema PostgreSQL usando a mesma definição da API,
# mas a variável VIBEPLAY_SKIP_SEED impede a inclusão de catálogo demonstrativo.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402

TABLES = [
    "users", "titles", "episodes", "sessions", "login_attempts", "notifications", "follows",
    "posts", "post_likes", "post_comments", "reports", "user_watchlist",
    "watch_progress", "creator_videos", "creator_video_likes",
    "creator_video_comments", "creator_video_reports", "creator_live_events",
    "content_rights",
]
SERIAL_TABLES = ["users", "titles", "episodes", "posts", "post_comments", "reports", "creator_videos", "creator_video_comments", "creator_video_reports", "creator_live_events", "notifications"]

src = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
src.row_factory = sqlite3.Row
pg = psycopg.connect(DB_URL)
try:
    existing = []
    with pg.cursor() as cur:
        for table in TABLES:
            cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
            count = cur.fetchone()[0]
            if count:
                existing.append(f"{table}={count}")
    if existing:
        raise SystemExit("Destino não está vazio; nada foi alterado. Registros encontrados: " + ", ".join(existing))

    source_tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    total = 0
    with pg.transaction():
        for table in TABLES:
            if table not in source_tables:
                continue
            columns = [r[1] for r in src.execute(f'PRAGMA table_info("{table}")').fetchall()]
            if not columns:
                continue
            rows = src.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows:
                continue
            insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table),
                sql.SQL(",").join(map(sql.Identifier, columns)),
                sql.SQL(",").join(sql.Placeholder() for _ in columns),
            )
            with pg.cursor() as cur:
                cur.executemany(insert, [tuple(row[c] for c in columns) for row in rows])
            total += len(rows)

        with pg.cursor() as cur:
            for table in SERIAL_TABLES:
                if table not in source_tables:
                    continue
                cur.execute(
                    "SELECT setval(pg_get_serial_sequence(%s, 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM " + table,
                    (table,),
                )
    print(f"Migração concluída: {total} registros transferidos de {source_path.name}.")
    print("Os arquivos de mídia não são copiados por este script; confirme os arquivos locais e o bucket R2 separadamente.")
except Exception:
    pg.rollback()
    raise
finally:
    src.close()
    pg.close()
