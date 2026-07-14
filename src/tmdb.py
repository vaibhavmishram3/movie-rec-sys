import os
import requests
import streamlit as st


def _get_api_key():
    try:
        key = st.secrets.get("TMDB_API_KEY")
    except Exception:
        key = None
    if not key:
        key = os.environ.get("TMDB_API_KEY")
    return key


def fetch_trailer_url(movie_id):
    """Return a YouTube video URL for the movie trailer or None."""
    api_key = _get_api_key()
    if not api_key:
        return None

    url = f"https://api.themoviedb.org/3/movie/{movie_id}/videos?api_key={api_key}"
    try:
        r = requests.get(url, timeout=5)
        if r.status_code != 200:
            return None
        data = r.json()
        results = data.get("results", [])
        # prefer YouTube trailer
        for v in results:
            if v.get("site") == "YouTube" and v.get("type") in ("Trailer", "Teaser"):
                key = v.get("key")
                if key:
                    return f"https://www.youtube.com/watch?v={key}"
        # fallback to any YouTube video
        for v in results:
            if v.get("site") == "YouTube" and v.get("key"):
                return f"https://www.youtube.com/watch?v={v.get('key')}"
    except Exception:
        return None

    return None
