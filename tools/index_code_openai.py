"""
tools/index_code_openai.py

Build embeddings for repository python files using OpenAI embeddings API.
Saves:
 - vectors.npy   : numpy float32 array (n x d)
 - metas.json    : list of metadata dicts {path, chunk_index, text_excerpt}
Requires:
 - pip install openai numpy
 - export OPENAI_API_KEY in environment
"""
import os
import json
import glob
import math
import numpy as np
from pathlib import Path
from typing import List
try:
    # Newer OpenAI official SDK
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    use_openai_new = True
except Exception:
    # fall back to openai package if available
    import openai
    client = openai
    use_openai_new = False

CHUNK_SIZE = 1200  # characters; adjust if needed
MODEL = "text-embedding-3-small"  # or text-embedding-3-large

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE):
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i+chunk_size])
    return chunks

def gather_py_files(root: str = "my_trading_bot"):
    files = []
    for path in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        if any(part in path for part in ("venv", ".venv", "node_modules", "__pycache__")):
            continue
        files.append(path)
    return files

def embed_texts(texts: List[str]) -> List[List[float]]:
    if use_openai_new:
        # OpenAI python library v1 style
        resp = client.embeddings.create(model=MODEL, input=texts)
        return [r.embedding for r in resp.data]
    else:
        # openai package style
        resp = client.Embedding.create(input=texts, model=MODEL)
        return [r["embedding"] for r in resp["data"]]

def build_index(root="my_trading_bot", out_prefix="openai_index"):
    print("Gathering files...")
    files = gather_py_files(root)
    docs = []
    metas = []
    for path in files:
        try:
            txt = Path(path).read_text(encoding="utf8", errors="ignore")
        except Exception as e:
            print("skip", path, "err", e)
            continue
        chunks = chunk_text(txt)
        for i, ch in enumerate(chunks):
            excerpt = ch[:500].replace("\n", " ")
            metas.append({"path": path, "chunk": i, "excerpt": excerpt})
            docs.append(ch)
    print(f"Building embeddings for {len(docs)} chunks...")

    # batch to avoid too large requests
    batch_size = 32
    embeddings = []
    for i in range(0, len(docs), batch_size):
        batch = docs[i:i+batch_size]
        embs = embed_texts(batch)
        embeddings.extend(embs)
        print(f"  processed {i+len(batch)}/{len(docs)}")

    arr = np.array(embeddings, dtype=np.float32)
    np.save(f"{out_prefix}_vectors.npy", arr)
    with open(f"{out_prefix}_metas.json", "w", encoding="utf8") as f:
        json.dump(metas, f, indent=2)
    print("Saved", f"{out_prefix}_vectors.npy", f"{out_prefix}_metas.json")
    return arr, metas

def load_index(out_prefix="openai_index"):
    import numpy as np, json
    vec = np.load(f"{out_prefix}_vectors.npy")
    metas = json.load(open(f"{out_prefix}_metas.json", "r", encoding="utf8"))
    return vec, metas

def cosine_search(query: str, top_k: int = 5, out_prefix="openai_index"):
    import numpy as np
    # embed the query
    q_emb = embed_texts([query])[0]
    vecs, metas = load_index(out_prefix)
    # normalize
    vecs_norm = vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-10)
    qn = np.array(q_emb, dtype=np.float32)
    qn = qn / (np.linalg.norm(qn) + 1e-10)
    sims = vecs_norm.dot(qn)
    idxs = np.argsort(-sims)[:top_k]
    results = [{"score": float(sims[i]), "meta": metas[i]} for i in idxs]
    return results

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("Please set OPENAI_API_KEY env var and re-run.")
    else:
        build_index()
