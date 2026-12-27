"""Step 1 smoke test. No RBI documents or application logic."""
import ctypes
import importlib
import sys
from time import perf_counter


def memory():
    # MEMORYSTATUSEX begins with two DWORDs followed by seven 64-bit sizes.
    stats = (ctypes.c_ulonglong * 8)()
    stats[0] = ctypes.sizeof(stats)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(stats):
        raise OSError("Cannot read Windows memory status")
    print(f"Available physical RAM: {stats[2] / 2**30:.2f} GiB")


def main():
    if sys.version_info[:2] != (3, 11) or sys.prefix == sys.base_prefix:
        raise SystemExit("Use the RuleCheck Python 3.11 virtual environment.")
    memory()
    for name in ("fastapi", "uvicorn", "streamlit", "httpx", "psycopg", "pgvector",
                 "sentence_transformers", "rank_bm25", "pdfplumber", "pytest"):
        importlib.import_module(name)
        print(name, "OK")
    memory()
    import httpx
    with httpx.Client(base_url="http://127.0.0.1:11434", trust_env=False, timeout=180) as client:
        start = perf_counter()
        result = client.post("/api/generate", json={
            "model": "llama3.2:3b", "prompt": "Reply only with OK.",
            "stream": False, "keep_alive": "30s",
            "options": {"num_ctx": 2048, "num_predict": 8, "temperature": 0}
        })
        result.raise_for_status()
        reply = result.json()["response"].strip()
        if not reply:
            raise RuntimeError("No text returned")
        print(f"Local reply: {reply!r} in {perf_counter()-start:.2f}s")
        memory()
        for model in client.get("/api/ps").raise_for_status().json()["models"]:
            print(model["name"], "loaded GiB:", round(model["size"]/2**30, 2),
                  "VRAM GiB:", round(model["size_vram"]/2**30, 2))


if __name__ == "__main__":
    main()
