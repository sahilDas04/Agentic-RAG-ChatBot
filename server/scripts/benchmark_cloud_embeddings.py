import ctypes
import os
import sys
import time
from ctypes import wintypes


class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_memory_mb():
    """Return current Windows process working set in MiB."""

    if os.name != "nt":
        raise RuntimeError(
            "This benchmark is designed for Windows."
        )

    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)

    kernel32 = ctypes.WinDLL("kernel32")
    psapi = ctypes.WinDLL("psapi")

    kernel32.GetCurrentProcess.restype = (
        wintypes.HANDLE
    )

    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(ProcessMemoryCounters),
        wintypes.DWORD,
    ]

    psapi.GetProcessMemoryInfo.restype = (
        wintypes.BOOL
    )

    success = psapi.GetProcessMemoryInfo(
        kernel32.GetCurrentProcess(),
        ctypes.byref(counters),
        counters.cb,
    )

    if not success:
        raise ctypes.WinError()

    return counters.WorkingSetSize / (1024 * 1024)


def main():
    baseline_memory = get_memory_mb()

    start_time = time.perf_counter()

    from app.services.embedding_factory import (
        get_embedding_provider,
    )

    service = get_embedding_provider("gemini")

    try:
        initialization_time = (
            time.perf_counter() - start_time
        )

        current_memory = get_memory_mb()

        print("=" * 55)
        print("GEMINI EMBEDDING MEMORY BENCHMARK")
        print("=" * 55)

        print(
            f"Baseline memory: "
            f"{baseline_memory:.2f} MiB"
        )

        print(
            f"Initialized memory: "
            f"{current_memory:.2f} MiB"
        )

        print(
            f"Additional memory: "
            f"{current_memory - baseline_memory:.2f} MiB"
        )

        print(
            f"Initialization time: "
            f"{initialization_time:.3f} seconds"
        )

        print("Model:", service.get_model_name())

        print(
            "Dimensions:",
            service.get_embedding_dimension(),
        )

        for module in [
            "torch",
            "sentence_transformers",
            "chromadb",
        ]:
            loaded = any(
                name == module
                or name.startswith(module + ".")
                for name in sys.modules
            )

            print(f"{module} loaded:", loaded)

        print("=" * 55)

    finally:
        service.close()


if __name__ == "__main__":
    main()
