import os

import faiss
import numpy as np

from c3po.bot.models import get_model
from c3po.bot.utils import atomic_faiss_swap
from config.constants import Config

model = get_model()


def run():
    print("Builder started. Looking for new embeddings...")
    all_embeddings = []
    all_ids = []
    files_to_delete = []

    # Collect all .npy files
    for f in os.listdir(Config.EMBEDDINGS_DIR):
        if f.endswith(".npy"):
            file_path = os.path.join(Config.EMBEDDINGS_DIR, f)
            try:
                arr = np.load(file_path)
                if "embeddings_" in f:
                    all_embeddings.append(arr)
                elif "ids_" in f:
                    all_ids.append(arr)
                files_to_delete.append(file_path)
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
                # Don't delete corrupted files
                if file_path in files_to_delete:
                    files_to_delete.remove(file_path)

    if not all_embeddings or not all_ids:
        print("No new embeddings to process. Exiting builder.")
        return

    # Concatenate all embeddings and IDs
    embeddings_np = np.vstack(all_embeddings)
    ids_np = np.concatenate(all_ids)

    # Ensure dimensions match
    if embeddings_np.shape[0] != ids_np.shape[0]:
        print("Mismatch between number of embeddings and IDs. Aborting build.")
        return

    # Load existing FAISS index if it exists, otherwise create a new one
    if os.path.exists(Config.FAISS_PATH):
        print(f"Loading existing FAISS index from {Config.FAISS_PATH}")
        index = faiss.read_index(Config.FAISS_PATH)
    else:
        print("No existing FAISS index found. Creating a new one.")
        # A bit of a hack to get the dimension
        DIM = embeddings_np.shape[1]
        index = faiss.IndexIDMap(faiss.IndexFlatIP(DIM))

    print(f"Adding {embeddings_np.shape[0]} new embeddings to FAISS index...")
    index.add_with_ids(embeddings_np, ids_np)
    print("Embeddings added. Performing atomic swap...")

    # Perform atomic swap
    atomic_faiss_swap(Config.FAISS_TMP_PATH, Config.FAISS_PATH, index)
    print("FAISS index swapped to main path.")

    # Clean up temporary files
    for f in files_to_delete:
        try:
            os.remove(f)
            print(f"Cleaned up {f}")
        except Exception as e:
            print(f"Error cleaning up {f}: {e}")


if __name__ == "__main__":
    run()
