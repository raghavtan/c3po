import faiss
import numpy as np
import psycopg2

from c3po.bot.models import get_model
from config.constants import Config

index = None
pg = None
model = get_model()


def load_retriever():
    global index, pg
    index = faiss.read_index(Config.FAISS_PATH)
    pg = psycopg2.connect(Config.PG_DSN)


def retrieve(query: str, top_k: int = Config.TOP_K):
    if index is None:
        load_retriever()
    q = np.array(model.embed([query]), dtype='float32')
    faiss.normalize_L2(q)
    D, I = index.search(q, top_k)
    ids = [int(i) for i in I[0] if i != -1]
    scores = [float(s) for s in D[0][:len(ids)]]
    results = []
    if not ids:
        return results
    # fetch metadata and text maintaining order
    placeholders = ",".join(["%s"] * len(ids))
    with pg.cursor() as cur:
        cur.execute(f"SELECT id, source_name, doc_id, metadata, text FROM chunks WHERE id IN ({placeholders})",
                    tuple(ids))
        rows = cur.fetchall()
        meta = {r[0]: {"source_name": r[1], "doc_id": r[2], "metadata": r[3], "text": r[4]} for r in rows}
        for id_, score in zip(ids, scores):
            if id_ in meta:
                item = meta[id_]
                item["id"] = id_
                item["score"] = score
                results.append(item)
    return results
