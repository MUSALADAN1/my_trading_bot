# paste the index_code.py content here
# tools/index_code.py
import glob, os, pickle
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

MODEL = "all-MiniLM-L6-v2"
embedder = SentenceTransformer(MODEL)

def chunk_text(text, chunk_size=1500):
    return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

def build_index(root=".", out_prefix="code_index"):
    docs = []
    metas = []
    for path in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        # skip venv/node_modules
        if "venv" in path or "node_modules" in path:
            continue
        try:
            txt = open(path, encoding="utf8", errors="ignore").read()
        except:
            continue
        chunks = chunk_text(txt, chunk_size=1500)
        for i, ch in enumerate(chunks):
            docs.append(ch)
            metas.append({"path": path, "chunk": i, "len": len(ch)})
    # embeddings
    embs = embedder.encode(docs, show_progress_bar=True, convert_to_numpy=True)
    dim = embs.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embs)
    faiss.write_index(index, f"{out_prefix}.faiss")
    with open(f"{out_prefix}_metas.pkl", "wb") as f:
        pickle.dump(metas, f)
    print("Saved index and metas:", f"{out_prefix}.faiss", f"{out_prefix}_metas.pkl")

if __name__ == "__main__":
    build_index(root="my_trading_bot", out_prefix="code_index")
