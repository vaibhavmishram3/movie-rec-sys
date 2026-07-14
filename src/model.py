"""model.py – Core recommendation logic.

Handles:
* Building / loading the similarity model (TF-IDF + cosine similarity over a
  tag corpus derived from the TMDB CSVs).
* ``recommend()`` – return the top-N most similar movies together with their
  posters.
* Helper parsers ``extract_names``, ``extract_director``, ``top3_cast`` used
  by ``app.py``.
"""

from __future__ import annotations

import ast
import os
import pickle
from typing import Callable, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ──────────────────────────────────────────────────────────────────────────────
# JSON / AST helpers
# ──────────────────────────────────────────────────────────────────────────────

def _parse_list(raw) -> list:
    """Safely parse a JSON-like string or return an empty list."""
    if isinstance(raw, list):
        return raw
    if not isinstance(raw, str):
        return []
    try:
        return ast.literal_eval(raw)
    except Exception:
        return []


def extract_names(raw, limit: Optional[int] = None) -> List[str]:
    """Extract the ``name`` field from a JSON list of dicts."""
    items = _parse_list(raw)
    names = [item["name"] for item in items if isinstance(item, dict) and "name" in item]
    if limit is not None:
        names = names[:limit]
    return names


def extract_director(crew_raw) -> List[str]:
    """Return director name(s) from a TMDB crew JSON string."""
    items = _parse_list(crew_raw)
    return [
        item["name"]
        for item in items
        if isinstance(item, dict) and item.get("job") == "Director"
    ]


def top3_cast(cast_raw) -> List[str]:
    """Return the top-3 cast member names."""
    return extract_names(cast_raw, limit=3)


# ──────────────────────────────────────────────────────────────────────────────
# Feature engineering
# ──────────────────────────────────────────────────────────────────────────────

def _stem_word(word: str) -> str:
    """Very lightweight stemmer (lowercase, strip common suffixes)."""
    word = word.lower()
    for suffix in ("ing", "ly", "ed", "s"):
        if word.endswith(suffix) and len(word) > len(suffix) + 2:
            word = word[: -len(suffix)]
            break
    return word


def _build_tags(row: pd.Series) -> str:
    """Combine several columns into a single bag-of-words tag string."""
    parts: List[str] = []

    # overview
    overview = row.get("overview", "")
    if isinstance(overview, str):
        parts.extend(overview.split())

    # genres
    for name in extract_names(row.get("genres", "[]")):
        parts.append(name.replace(" ", ""))

    # keywords
    for name in extract_names(row.get("keywords", "[]")):
        parts.append(name.replace(" ", ""))

    # top-3 cast
    for name in top3_cast(row.get("cast", "[]")):
        parts.append(name.replace(" ", ""))

    # director (weighted ×3 for importance)
    for name in extract_director(row.get("crew", "[]")):
        clean = name.replace(" ", "")
        parts.extend([clean, clean, clean])

    return " ".join(_stem_word(p) for p in parts).lower()


def _build_model(movies_path: str, credits_path: str) -> Tuple[pd.DataFrame, np.ndarray]:
    """Build movies DataFrame and cosine-similarity matrix from raw CSVs."""
    df = pd.read_csv(movies_path)
    credits = pd.read_csv(credits_path)

    # merge on title (TMDB dataset convention)
    merged = df.merge(credits, on="title")

    # keep only relevant columns
    keep = ["movie_id", "title", "overview", "genres", "keywords", "cast", "crew"]
    available = [c for c in keep if c in merged.columns]
    movies = merged[available].dropna(subset=["title"]).drop_duplicates(subset=["title"]).reset_index(drop=True)

    movies["tags"] = movies.apply(_build_tags, axis=1)

    cv = CountVectorizer(max_features=5000, stop_words="english")
    vectors = cv.fit_transform(movies["tags"]).toarray()
    similarity = cosine_similarity(vectors)

    return movies[["movie_id", "title", "tags"]], similarity


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

def load_model(
    movies_pkl: str,
    similarity_pkl: str,
    movies_path: str,
    credits_path: str,
) -> Tuple[pd.DataFrame, np.ndarray]:
    """Load (or build-and-cache) the movies DataFrame and similarity matrix.

    If both pickle files already exist they are loaded directly; otherwise the
    model is built from the raw CSV files and the pickles are saved for next
    time.
    """
    if os.path.exists(movies_pkl) and os.path.exists(similarity_pkl):
        with open(movies_pkl, "rb") as f:
            movies = pickle.load(f)
        with open(similarity_pkl, "rb") as f:
            similarity = pickle.load(f)
        return movies, similarity

    # build from scratch
    movies, similarity = _build_model(movies_path, credits_path)

    with open(movies_pkl, "wb") as f:
        pickle.dump(movies, f)
    with open(similarity_pkl, "wb") as f:
        pickle.dump(similarity, f)

    return movies, similarity


def recommend(
    title: str,
    movies: pd.DataFrame,
    similarity: np.ndarray,
    fetch_poster_func: Optional[Callable] = None,
    top_n: int = 5,
) -> Tuple[List[str], List]:
    """Return the top-N recommended movie titles and their posters.

    Args:
        title: The selected movie title.
        movies: DataFrame with at least ``title`` and ``movie_id`` columns.
        similarity: Square cosine-similarity matrix aligned with *movies*.
        fetch_poster_func: Callable ``(movie_id) -> poster`` or ``None``.
        top_n: How many recommendations to return.

    Returns:
        (names, posters) – two lists of length ≤ top_n.
    """
    matches = movies[movies["title"] == title]
    if matches.empty:
        return [], []

    idx = matches.index[0]
    distances = list(enumerate(similarity[idx]))
    # sort descending by similarity, skip the movie itself
    distances = sorted(distances, key=lambda x: x[1], reverse=True)
    candidates = [i for i, _ in distances if i != idx][:top_n]

    names: List[str] = []
    posters: List = []

    for i in candidates:
        row = movies.iloc[i]
        names.append(row["title"])
        if fetch_poster_func is not None:
            try:
                poster = fetch_poster_func(int(row["movie_id"]))
            except Exception:
                poster = ""
        else:
            poster = ""
        posters.append(poster)

    return names, posters
