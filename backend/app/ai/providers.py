import os
from functools import lru_cache


@lru_cache(maxsize=1)
def spacy_pipeline():
    if os.getenv("ACIP_SPACY") != "1":
        return None
    try:
        import spacy
        return spacy.blank("en")
    except ImportError:
        return None


def keywords(text):
    pipeline = spacy_pipeline()
    if pipeline:
        return {token.lower_ for token in pipeline(text) if token.is_alpha and not token.is_stop}
    return None


@lru_cache(maxsize=1)
def transformer():
    model_path = os.getenv("ACIP_EMBEDDING_MODEL")
    if not model_path:
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(model_path, local_files_only=True, trust_remote_code=False)
    except (ImportError, OSError, ValueError, RuntimeError):
        return None


def semantic_similarity(resume, description):
    model = transformer()
    if not model:
        return None
    try:
        vectors = model.encode([resume[:1800], description[:1800]], normalize_embeddings=True)
        return round(max(0, min(1, float(vectors[0] @ vectors[1]))) * 100)
    except (RuntimeError, ValueError):
        return None
