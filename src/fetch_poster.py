import os
import requests
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTER_DIR = os.path.join(BASE_DIR, ".cache", "posters")
os.makedirs(POSTER_DIR, exist_ok=True)

# A minimal 1x1 PNG (transparent)
_PLACEHOLDER_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc``\x00\x00\x00\x02\x00\x01\xe2!\xbc\x33\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _local_path(movie_id):
    return os.path.join(POSTER_DIR, f"{movie_id}.jpg")


def fetch_poster(movie_id):
    """Return image bytes for a movie poster, caching the downloaded image locally.

    If the image can't be fetched, returns a small placeholder PNG bytes.
    """
    local = _local_path(movie_id)
    if os.path.exists(local):
        try:
            return open(local, "rb").read()
        except Exception:
            pass

    # Try streamlit secrets first, then environment variable fallback
    api_key = None
    try:
        api_key = st.secrets.get("TMDB_API_KEY")
    except Exception:
        api_key = None

    if not api_key:
        api_key = os.environ.get("TMDB_API_KEY")

    if not api_key:
        return _PLACEHOLDER_PNG

    meta_url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={api_key}"
    try:
        meta = requests.get(meta_url, timeout=5)
        if meta.status_code != 200:
            return _PLACEHOLDER_PNG
        data = meta.json()
        poster_path = data.get("poster_path")
        if not poster_path:
            return _PLACEHOLDER_PNG

        poster_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
        resp = requests.get(poster_url, timeout=10)
        if resp.status_code == 200:
            try:
                with open(local, "wb") as f:
                    f.write(resp.content)
            except Exception:
                pass
            return resp.content

    except Exception:
        pass

    return _PLACEHOLDER_PNG