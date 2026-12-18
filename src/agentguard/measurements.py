"""Standard-library checkpoint and Linux process sampling for local experiments."""
import json
import os
from contextlib import contextmanager
from pathlib import Path
from threading import Event, Thread
from time import perf_counter


def persist(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


@contextmanager
def measure():
    result = {"peak_summed_ollama_rss_bytes": None, "sample_interval_seconds": 1}
    stop = Event()
    def sample():
        size = 0
        for path in Path("/proc").glob("[0-9]*"):
            try:
                if (path / "exe").resolve().name in {"ollama", "llama-server"}:
                    size += int((path / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
            except (PermissionError, FileNotFoundError, ProcessLookupError):
                continue
        if size:
            result["peak_summed_ollama_rss_bytes"] = max(result["peak_summed_ollama_rss_bytes"] or 0, size)
    def monitor():
        while not stop.wait(1):
            sample()
    sample()
    start = perf_counter()
    worker = Thread(target=monitor, daemon=True)
    worker.start()
    try:
        yield result
    finally:
        stop.set()
        worker.join()
        sample()
        result["elapsed_seconds"] = round(perf_counter() - start, 3)


