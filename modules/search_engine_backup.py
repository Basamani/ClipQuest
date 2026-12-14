from sklearn.metrics.pairwise import cosine_similarity


MODEL_NAME = "intfloat/multilingual-e5-small"

_model = None


def get_embedding_model():
    """Load the multilingual embedding model only when needed."""
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME)

    return _model


def build_search_index(segments):
    """Create multilingual embeddings for transcript segments."""
    valid_segments = [
        {
            **segment,
            "text": str(segment.get("text", "")).strip()
        }
        for segment in segments or []
        if isinstance(segment, dict)
        and str(segment.get("text", "")).strip()
    ]

    if not valid_segments:
        return {
            "segments": [],
            "embeddings": None
        }

    model = get_embedding_model()

    texts = [
        f"passage: {segment['text']}"
        for segment in valid_segments
    ]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return {
        "segments": valid_segments,
        "embeddings": embeddings
    }


def search_segments(query, search_index, top_k=5):
    """Find relevant transcript segments using multilingual search."""
    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(search_index, dict):
        return []

    segments = search_index.get("segments", [])
    embeddings = search_index.get("embeddings")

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
        convert_to_numpy=True
    )

    scores = cosine_similarity(
        query_embedding,
        embeddings
    )[0]

    ranked_indices = scores.argsort()[::-1][:top_k]

    results = []

    for index in ranked_indices:
        result = dict(segments[index])
        result["score"] = round(float(scores[index]), 4)
        results.append(result)

    return results