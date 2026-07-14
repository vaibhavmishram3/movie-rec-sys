import os
import requests

# Load the local fallback image bytes
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALLBACK_PATH = os.path.join(BASE_DIR, "data", "no_poster.png")


def _get_fallback_bytes() -> bytes:
    """Return the raw bytes of the fallback image."""
    try:
        if os.path.exists(FALLBACK_PATH):
            with open(FALLBACK_PATH, "rb") as f:
                return f.read()
    except Exception:
        pass
    # Minimal 1x1 transparent PNG fallback if file reading fails
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"


def _get_api_key() -> str:
    """Return the TMDB API key, checking st.secrets first then env vars."""
    key = None
    try:
        import streamlit as st
        # st.secrets supports attribute AND dict-style access
        key = st.secrets.get("TMDB_API_KEY") or st.secrets.get("tmdb_api_key")
    except Exception:
        pass
    if not key:
        key = os.environ.get("TMDB_API_KEY", "")
    return key or ""


def fetch_poster(movie_id: int) -> bytes:
    """Fetch a movie poster from TMDB.

    Returns:
        bytes  – raw image data (either the fetched poster or the fallback poster).
    """
    fallback = _get_fallback_bytes()
    api_key = _get_api_key()
    if not api_key:
        return fallback

    try:
        meta_url = (
            f"https://api.themoviedb.org/3/movie/{movie_id}"
            f"?api_key={api_key}&language=en-US"
        )
        r = requests.get(meta_url, timeout=4)
        if r.status_code != 200:
            return fallback

        data = r.json()
        poster_path = data.get("poster_path")
        if not poster_path:
            return fallback

        img_url = f"https://image.tmdb.org/t/p/w500{poster_path}"
        img_r = requests.get(img_url, timeout=6)
        if img_r.status_code == 200 and img_r.content:
            return img_r.content  # raw bytes
    except Exception:
        pass

    return fallback
