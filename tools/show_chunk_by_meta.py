# tools/show_chunk_by_meta.py
import pickle, sys, os

METAS_PATH = "code_index_ip_metas.pkl"
CHUNK_SIZE = 1500

def show_meta(idx):
    metas = pickle.load(open(METAS_PATH, "rb"))
    meta = metas[idx]
    path = meta["path"]
    chunk = meta["chunk"]
    text = open(path, encoding="utf8", errors="ignore").read()
    start = chunk*CHUNK_SIZE
    print(f"FILE: {path}\nCHUNK: {chunk}\n")
    print(text[start:start+CHUNK_SIZE])

def show_by_path(path, chunk):
    text = open(path, encoding="utf8", errors="ignore").read()
    start = int(chunk)*CHUNK_SIZE
    print(f"FILE: {path}\nCHUNK: {chunk}\n")
    print(text[start:start+CHUNK_SIZE])

if __name__ == "__main__":
    if len(sys.argv) == 2:
        show_meta(int(sys.argv[1]))
    elif len(sys.argv) == 3:
        show_by_path(sys.argv[1], sys.argv[2])
    else:
        print("Usage:\n  python tools/show_chunk_by_meta.py <meta_index>\n  python tools/show_chunk_by_meta.py <path> <chunk_index>")
