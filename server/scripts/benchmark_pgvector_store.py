import sys
import time
from scripts.benchmark_cloud_embeddings import (
    get_memory_mb,
)


def main():

    baseline = get_memory_mb()

    started_at = time.perf_counter()

    from app.services.pgvector_store import (
        PgVectorStoreService,
    )

    storage = PgVectorStoreService()

    try:

        initialized = get_memory_mb()

        elapsed = (
            time.perf_counter() - started_at
        )

        print("=" * 55)

        print("PGVECTOR STORE MEMORY BENCHMARK")

        print("=" * 55)

        print(
            f"Baseline memory: "
            f"{baseline:.2f} MiB"
        )

        print(
            f"Initialized memory: "
            f"{initialized:.2f} MiB"
        )

        print(
            f"Additional memory: "
            f"{initialized - baseline:.2f} MiB"
        )

        print(
            f"Initialization time: "
            f"{elapsed:.3f} seconds"
        )

        print(
            "Provider:",
            storage.get_provider_name(),
        )

        print("Model:", storage.model)

        print("Dimensions:", storage.dimensions)

        for module_name in [
            "torch",
            "sentence_transformers",
            "chromadb",
        ]:

            loaded = any(
                name == module_name
                or name.startswith(
                    module_name + "."
                )
                for name in sys.modules
            )

            print(
                f"{module_name} loaded: {loaded}"
            )

        print("=" * 55)

    finally:

        storage.close()


if __name__ == "__main__":

    main()
