import json
import time
from datetime import datetime, timezone, timedelta

import psycopg2
import redis

from c3po.ingester.connectors import fetch_confluence_pages, fetch_github_markdown, fetch_stackoverflow_teams, \
    fetch_slack_history
from config.constants import Config


def get_last_synced(conn, source_name: str):
    with conn.cursor() as cur:
        cur.execute("SELECT last_synced FROM ingest_progress WHERE source_name=%s", (source_name,))
        row = cur.fetchone()
        if row and row[0]:
            return row[0]
        return None


def set_last_synced(conn, source_name: str, ts: datetime):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO ingest_progress (source_name, last_synced) VALUES (%s, %s) ON CONFLICT (source_name) DO UPDATE SET last_synced=EXCLUDED.last_synced",
            (source_name, ts))


def run():
    conn = psycopg2.connect(Config.PG_DSN)
    conn.autocommit = True
    redis_client = redis.from_url(Config.REDIS_URL)

    sources = [
        ("confluence", fetch_confluence_pages),
        ("github", fetch_github_markdown),
        ("stackoverflow", fetch_stackoverflow_teams),
        ("slack", fetch_slack_history)
    ]
    now = datetime.now(timezone.utc)
    since_default = now - timedelta(days=Config.LOOKBACK_DAYS)
    for sname, fn in sources:
        print(f"[dispatch] source={sname}")
        last = get_last_synced(conn, sname)
        since = last if last else since_default
        count = 0
        for doc_id, text, meta in fn(since):
            job = {
                "source_name": sname,
                "doc_id": doc_id,
                "text": text,
                "meta": meta
            }
            redis_client.lpush(Config.INGESTION_QUEUE_NAME, json.dumps(job))
            count += 1
            if count % 10 == 0:
                print(f"[{sname}] dispatched {count} docs so far...")
            time.sleep(Config.BATCH_SLEEP)
        # mark last_synced -> now
        set_last_synced(conn, sname, now)
        print(f"[{sname}] done, dispatched {count} docs; set last_synced={now.isoformat()}")


if __name__ == "__main__":
    run()
