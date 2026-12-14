import re
import numpy as np


MODEL_NAME = "intfloat/multilingual-e5-small"

_model = None

STOP_WORDS = {
    "what", "is", "are", "the", "a", "an", "of",
    "in", "on", "to", "for", "and", "how", "do",
    "does", "should", "can", "during", "with"
}


def get_embedding_model():
    """Load the embedding model only when required."""
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

    return _model


def get_keywords(text):
    """Extract useful words for keyword matching."""
    words = re.findall(r"\w+", str(text).lower())

    return {
        word for word in words
        if len(word) > 1 and word not in STOP_WORDS
    }


def split_into_chunks(text, chunk_size=80, overlap=20):
    """Split transcript text into overlapping chunks."""
    words = str(text).split()

    if not words:
        return []

    if len(words) <= chunk_size:
        return [text]

    chunks = []
    step = max(1, chunk_size - overlap)

    for start in range(0, len(words), step):
        chunk_words = words[start:start + chunk_size]

        if not chunk_words:
            break

        chunks.append(" ".join(chunk_words))

        if start + chunk_size >= len(words):
            break

    return chunks


def build_search_index(segments):
    """Create embeddings and precomputed keywords for transcript chunks."""
    valid_segments = []

    for segment in segments or []:
        if not isinstance(segment, dict):
            continue

        text = str(segment.get("text", "")).strip()

        if not text:
            continue

        chunks = split_into_chunks(text)

        for chunk_number, chunk_text in enumerate(chunks, start=1):
            chunk = {
                **segment,
                "text": chunk_text,
                "chunk_number": chunk_number,
                "total_chunks": len(chunks),
            }

            valid_segments.append(chunk)

    if not valid_segments:
        return {
            "segments": [],
            "embeddings": None,
            "keywords": []
        }

    model = get_embedding_model()

    texts = [
        f"passage: {segment['text']}"
        for segment in valid_segments
    ]

    embeddings = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    # Precompute keywords once instead of extracting them
    # again for every search query.
    keyword_sets = [
        get_keywords(segment["text"])
        for segment in valid_segments
    ]

    return {
        "segments": valid_segments,
        "embeddings": np.asarray(embeddings),
        "keywords": keyword_sets
    }


def search_segments(query, search_index, top_k=5):
    """Search transcript chunks using semantic and keyword ranking."""

    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(search_index, dict):
        return []

    segments = search_index.get("segments", [])
    embeddings = search_index.get("embeddings")
    keyword_sets = search_index.get("keywords", [])

    if not segments or embeddings is None:
        return []

    try:
        top_k = int(top_k)
    except (TypeError, ValueError):
        top_k = 5

    if top_k <= 0:
        return []

    model = get_embedding_model()

    query_embedding = model.encode(
        [f"query: {query.strip()}"],
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    # Embeddings are normalized, so dot product gives cosine similarity.
    semantic_scores = np.asarray(
        embeddings @ query_embedding[0]
    ).reshape(-1)

    query_keywords = get_keywords(query)

    results = []

    for index, segment in enumerate(segments):
        if index < len(keyword_sets):
            segment_keywords = keyword_sets[index]
        else:
            segment_keywords = get_keywords(segment["text"])

        if query_keywords:
            keyword_score = (
                len(query_keywords & segment_keywords)
                / len(query_keywords)
            )
        else:
            keyword_score = 0.0

        semantic_score = float(semantic_scores[index])

        final_score = (
            0.85 * semantic_score
            + 0.15 * keyword_score
        )

        result = dict(segment)

        result["score"] = round(final_score, 4)
        result["semantic_score"] = round(
            semantic_score, 4
        )

        results.append(result)

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]