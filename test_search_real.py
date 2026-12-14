from modules.search_engine import build_search_index, search_segments

segments = [
    {
        "start": 32,
        "end": 100,
        "text": "The three stages of writing are planning, writing and post writing."
    },
    {
        "start": 120,
        "end": 180,
        "text": "Audience analysis helps writers understand the expectations of readers."
    },
    {
        "start": 200,
        "end": 260,
        "text": "A compound sentence contains two independent clauses connected by a conjunction."
    },
    {
        "start": 280,
        "end": 340,
        "text": "A sentence fragment does not express a complete thought."
    }
]

print("Building semantic search index...")

index = build_search_index(segments)

print("Search index created successfully!")

query = input("\nEnter your question: ")

results = search_segments(query, index, top_k=3)

print("\nSEARCH RESULTS")

for number, result in enumerate(results, start=1):
    print(f"\nResult {number}")
    print("Timestamp:", result["start"], "-", result["end"])
    print("Match score:", result["score"])
    print("Text:", result["text"])