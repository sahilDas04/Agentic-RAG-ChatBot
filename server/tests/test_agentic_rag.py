import json

from app.agents.graph import get_agentic_rag


def test_agentic_rag():

    agent = get_agentic_rag()

    print("=" * 65)
    print("AGENTIC RAG WORKFLOW TEST")
    print("=" * 65)

    question = input(
        "\nEnter your question: "
    ).strip()

    if not question:

        print("Question cannot be empty.")
        return

    print("\nExecuting Agentic RAG workflow...\n")

    result = agent.run(
        question=question
    )

    # Display execution trace
    print("=" * 65)
    print("AGENT EXECUTION TRACE")
    print("=" * 65)

    for index, trace in enumerate(
        result["execution_trace"],
        start=1
    ):

        print(f"\nStep {index}: {trace['node']}")

        print("Message:", trace["message"])
        print("Status:", trace["status"])

        print(
            "Duration:",
            trace["duration_ms"],
            "ms"
        )

        if trace["details"]:

            print(
                "Details:",
                json.dumps(
                    trace["details"],
                    indent=4,
                    ensure_ascii=False
                )
            )

    # Display answer
    print("\n" + "=" * 65)
    print("FINAL ANSWER")
    print("=" * 65)

    print(result["answer"])

    # Display citations
    print("\n" + "=" * 65)
    print("SOURCE CITATIONS")
    print("=" * 65)

    for source in result["sources"]:

        print(
            f"[Source {source['source_id']}] "
            f"{source['file_name']} | "
            f"Page: {source['page']} | "
            f"Similarity: {source['similarity']}"
        )

    # Display workflow statistics
    print("\n" + "=" * 65)
    print("WORKFLOW STATISTICS")
    print("=" * 65)

    print("Status:", result["status"])
    print("Original query:", result["question"])
    print("Final query:", result["final_query"])
    print("Relevant:", result["relevant"])
    print("Grounded:", result["grounded"])
    print("Retrieved chunks:", result["total_chunks"])

    print(
        "Retrieval retries:",
        result["retrieval_retries"]
    )

    print(
        "Generation retries:",
        result["generation_retries"]
    )

    print(
        "Execution time:",
        result["execution_time_ms"],
        "ms"
    )

    print(
        "Total executed nodes:",
        len(result["execution_trace"])
    )

    if result["error"]:

        print("Error:", result["error"])

    # Save execution result
    with open(
        "storage/agent_result.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        "\nExecution result saved to "
        "storage/agent_result.json"
    )


if __name__ == "__main__":

    test_agentic_rag()