# tools/rag_api.py
import os, pickle, faiss, json
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import numpy as np

INDEX_PREFIX = "code_index_ip"
INDEX_PATH = f"{INDEX_PREFIX}.faiss"
METAS_PATH = f"{INDEX_PREFIX}_metas.pkl"
VECTORS_PATH = f"{INDEX_PREFIX}_vectors.npy"
EMBED_MODEL = "all-MiniLM-L6-v2"

app = FastAPI()
_index = None
_metas = None

def load_index():
    global _index, _metas
    if _index is None:
        if not os.path.exists(INDEX_PATH) or not os.path.exists(METAS_PATH):
            raise RuntimeError("Index or metas missing. Run tools/index_code_faiss_ip.py first.")
        _index = faiss.read_index(INDEX_PATH)
        _metas = pickle.load(open(METAS_PATH,"rb"))
    return _index, _metas

class Query(BaseModel):
    q: str
    top_k: int = 5

@app.post("/query")
async def query(body: Query):
    # attempt to use faiss index; require SentenceTransformer at query time
    try:
        import numpy as np
        from sentence_transformers import SentenceTransformer
        index, metas = load_index()
        embedder = SentenceTransformer(EMBED_MODEL)
        qv = embedder.encode([body.q], convert_to_numpy=True).astype('float32')
        qv = qv / (np.linalg.norm(qv, axis=1, keepdims=True) + 1e-10)
        D, I = index.search(qv, body.top_k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx<0: continue
            m = metas[idx]
            path = m['path']; chunk = m['chunk']
            try:
                text = open(path, encoding='utf8', errors='ignore').read()
                snippet = text[chunk*1500:(chunk+1)*1500]
            except Exception:
                snippet = m.get('excerpt','')
            results.append({'score': float(dist), 'path': path, 'chunk': int(chunk), 'snippet': snippet})
        return {"query": body.q, "hits": results}
    except Exception as e:
        # fallback: if embedder fails, return top-k metas without embedding (not ideal)
        index, metas = load_index()
        # return top few metas as fallback (first N)
        fallback = [{"score": 0.0, "path": m['path'], "chunk": int(m['chunk']), "snippet": m.get('excerpt','')} for m in metas[:body.top_k]]
        return {"query": body.q, "hits": fallback, "warning": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
