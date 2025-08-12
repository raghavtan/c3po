import os
from typing import List, Dict

import faiss


def chunk_text(text: str, approx_words: int = 200, overlap_words: int = 50) -> List[Dict]:
    words = text.split()
    chunks = []
    i = 0
    idx = 0
    while i < len(words):
        j = min(len(words), i + approx_words)
        chunk_words = words[i:j]
        chunk_text = " ".join(chunk_words)
        chunks.append({"chunk_id": f"c{idx}", "text": chunk_text, "word_range": (i, j)})
        idx += 1
        i = max(j - overlap_words, j) if j < len(words) else j
    return chunks


def atomic_faiss_swap(temp_path: str, main_path: str, index):
    faiss.write_index(index, temp_path)
    os.replace(temp_path, main_path)
