import json
import os
from datetime import datetime

import faiss
import numpy as np
import psycopg2
import redis

from c3po.bot.models import get_model
from c3po.bot.utils import chunk_text
from config.constants import Config

model = get_model()


def ensure_tables(conn):
    with conn.cursor() as cur:
        cur.execute(open("sql/schema.sql").read())
        conn.commit()


def upsert_chunks(conn, source_name, doc_id, chunks, meta):
    texts = [c["text"] for c in chunks]
    if not texts:
        return
    embs = np.array(model.embed(texts), dtype='float32')
    faiss.normalize_L2(embs)
    ids = [int(abs(hash(f"{source_name}:{doc_id}:{c['chunk_id']}")) % (2 ** 63)) for c in chunks]

    # Save embeddings and IDs to temporary files
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    job_id = f"{source_name}_{doc_id}"
    np.save(os.path.join(Config.EMBEDDINGS_DIR, f"embeddings_{timestamp}_{job_id}.npy"), embs)
    np.save(os.path.join(Config.EMBEDDINGS_DIR, f"ids_{timestamp}_{job_id}.npy"), np.array(ids, dtype='int64'))

    with conn.cursor() as cur:
        rows = []
        for uid, c in zip(ids, chunks):
            metadata = dict(c)
            metadata.update({"source_meta": meta})
            rows.append((uid, source_name, doc_id, json.dumps(metadata), c["text"][:4000]))
        psycopg2.extras.execute_values(cur,
                                       "INSERT INTO chunks (id, source_name, doc_id, metadata, text) VALUES %s ON CONFLICT (id) DO UPDATE SET metadata = EXCLUDED.metadata, text = EXCLUDED.text, updated_at = now()",
                                       rows
                                       )


def run():
    conn = psycopg2.connect(Config.PG_DSN)
    conn.autocommit = True
    ensure_tables(conn)
    redis_client = redis.from_url(Config.REDIS_URL)

    os.makedirs(Config.EMBEDDINGS_DIR, exist_ok=True)

    print("Worker started. Waiting for jobs...")
    while True:
        # Blocking pop from the queue
        job_data = redis_client.brpop(Config.INGESTION_QUEUE_NAME, timeout=30)  # timeout in seconds
        if job_data:
            queue_name, job_json = job_data
            job = json.loads(job_json)
            sname = job["source_name"]
            doc_id = job["doc_id"]
            text = job["text"]
            meta = job["meta"]

            print(f"[worker] Processing job: source={sname}, doc_id={doc_id}")
            chunks = chunk_text(text)
            upsert_chunks(conn, sname, doc_id, chunks, meta)
            print(f"[worker] Finished job: source={sname}, doc_id={doc_id}")
        else:
            print("[worker] No jobs in queue, waiting...")


if __name__ == "__main__":
    run()
