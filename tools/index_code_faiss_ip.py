# tools/index_code_faiss_ip.py
"""
Build FAISS IndexFlatIP with normalized embeddings and save vectors + metas.
Usage: python tools/index_code_faiss_ip.py
Requires: sentence-transformers, faiss-cpu
"""
import glob, os, pickle, numpy as np
from sentence_transformers import SentenceTransformer
import faiss

MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 1500
OUT_PREFIX = "code_index_ip"   # will produce code_index_ip.faiss, code_index_ip_vectors.npy, code_index_ip_metas.pkl

def chunk_text(text, chunk_size=CHUNK_SIZE):
    return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

def gather_files(root="my_trading_bot"):
    files = []
    for path in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        if any(part in path for part in ("venv", ".venv", "node_modules", "__pycache__")):
            continue
        files.append(path)
    return files

def build_index(root="my_trading_bot", out_prefix=OUT_PREFIX):
    embedder = SentenceTransformer(MODEL)
    docs = []
    metas = []
    print("Gathering files...")
    files = gather_files(root)
    for path in files:
        try:
            txt = open(path, encoding="utf8", errors="ignore").read()
        except Exception:
            continue
        chunks = chunk_text(txt)
        for i, ch in enumerate(chunks):
            docs.append(ch)
            metas.append({"path": path, "chunk": i, "len": len(ch), "excerpt": ch[:300].replace("\n"," ")})
    print(f"Total chunks: {len(docs)}")
    if len(docs) == 0:
        print("No docs found. Exiting.")
        return
    # embeddings (batch)
    batch_size = 64
    embs = []
    for i in range(0, len(docs), batch_size):
        batch = docs[i:i+batch_size]
        e = embedder.encode(batch, convert_to_numpy=True, show_progress_bar=False)
        embs.append(e)
        print(f"Encoded {min(i+batch_size, len(docs))}/{len(docs)}")
    emb_arr = np.vstack(embs).astype('float32')
    # normalize to unit vectors for cosine similarity
    norms = np.linalg.norm(emb_arr, axis=1, keepdims=True)
    norms[norms==0] = 1.0
    emb_arr = emb_arr / norms
    # build FAISS index with Inner Product (IP)
    dim = emb_arr.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(emb_arr)
    faiss.write_index(index, f"{out_prefix}.faiss")
    np.save(f"{out_prefix}_vectors.npy", emb_arr)
    with open(f"{out_prefix}_metas.pkl", "wb") as f:
        pickle.dump(metas, f)
    print("Saved", f"{out_prefix}.faiss", f"{out_prefix}_vectors.npy", f"{out_prefix}_metas.pkl")

if __name__ == "__main__":
    build_index()
