# tools/show_chunk.py
import pickle, os, sys
def show_chunk(metas_path="code_index_metas.pkl", idx=0):
    metas = pickle.load(open(metas_path,"rb"))
    meta = metas[idx]
    path = meta["path"]
    chunk_index = meta["chunk"]
    text = open(path, encoding="utf8", errors="ignore").read()
    chunk_size = 1500
    start = chunk_index * chunk_size
    print(f"FILE: {path}  CHUNK: {chunk_index}\n")
    print(text[start:start+chunk_size])

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python tools/show_chunk.py <index>")
    else:
        show_chunk(idx=int(sys.argv[1]))
