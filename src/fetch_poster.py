# src/fetch_poster.py

import requests

def fetch_poster(movie_id):
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=90edb70297a676297f8145f98d248e24"
        response = requests.get(url, timeout=5)  # ← add timeout
        response.raise_for_status()              # ← catch bad status codes
        data = response.json()
        poster_path = data.get('poster_path', '')
        if poster_path:
            return f"https://image.tmdb.org/t/p/w500{poster_path}"
        else:
            return "https://via.placeholder.com/500x750?text=No+Poster"
    except Exception as e:
        print(f"Poster fetch failed for movie_id {movie_id}: {e}")
        return "https://via.placeholder.com/500x750?text=No+Poster"