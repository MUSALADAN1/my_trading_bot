# tools/query_faiss.py
import faiss, pickle, numpy as np
from sentence_transformers import SentenceTransformer
import os, sys, json

INDEX_PREFIX = "code_index_ip"
INDEX_PATH = f"{INDEX_PREFIX}.faiss"
METAS_PATH = f"{INDEX_PREFIX}_metas.pkl"
VECTORS_PATH = f"{INDEX_PREFIX}_vectors.npy"
EMBED_MODEL = "all-MiniLM-L6-v2"

def load_index_and_metas():
    if not os.path.exists(INDEX_PATH) or not os.path.exists(METAS_PATH):
        raise FileNotFoundError("Index or metas not found. Run tools/index_code_faiss_ip.py first.")
    index = faiss.read_index(INDEX_PATH)
    metas = pickle.load(open(METAS_PATH, "rb"))
    return index, metas

def embed_query(query, model_name=EMBED_MODEL):
    embedder = SentenceTransformer(model_name)
    v = embedder.encode([query], convert_to_numpy=True).astype('float32')
    # normalize
    v = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-10)
    return v

def search_faiss(query, top_k=5):
    index, metas = load_index_and_metas()
    qv = embed_query(query)
    D, I = index.search(qv, top_k)
    results = []
    for dist, idx in zip(D[0], I[0]):
        # dist is inner product similarity (higher = more similar)
        if idx < 0:
            continue
        meta = metas[idx]
        results.append({"score": float(dist), "meta": meta, "meta_index": int(idx)})
    return results

def fallback_cosine(query, top_k=5):
    # load vectors and metas and compute cosine manually
    if not os.path.exists(VECTORS_PATH) or not os.path.exists(METAS_PATH):
        raise FileNotFoundError("Vectors or metas missing for fallback.")
    vecs = np.load(VECTORS_PATH)
    metas = pickle.load(open(METAS_PATH, "rb"))
    embedder = SentenceTransformer(EMBED_MODEL)
    qv = embedder.encode([query], convert_to_numpy=True).astype('float32')
    qn = qv / (np.linalg.norm(qv) + 1e-10)
    sims = vecs.dot(qn[0])
    idxs = np.argsort(-sims)[:top_k]
    return [{"score": float(sims[i]), "meta": metas[i], "meta_index": int(i)} for i in idxs]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/query_faiss.py \"your query\" [top_k]")
        sys.exit(1)
    q = sys.argv[1]
    top_k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    try:
        res = search_faiss(q, top_k=top_k)
    except Exception as e:
        print("FAISS search failed, falling back to cosine. Error:", e)
        res = fallback_cosine(q, top_k=top_k)
    print(json.dumps(res, indent=2))
