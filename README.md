# 🎬 Movie Recommendation System

A content-based movie recommendation system built with Python and Streamlit.

## Features
- Content-Based Filtering (TF-IDF + Cosine Similarity)
- Movie poster display via TMDB API
- Clean Streamlit UI

## Tech Stack
Python | Pandas | Scikit-Learn | Streamlit | TMDB API

## Run Locally
pip install -r requirements.txt
streamlit run app.py

## Developer helpers

- Precompute the pickles to speed first startup:

```bash
python precompute.py
```

- Prefetch all posters (optional, warms local poster cache):

```bash
python precompute_posters.py --workers 8
```

- Run tests:

```bash
pytest -q
```

- Docker (build & run):

```bash
docker build -t movie-recommender .
docker run -p 8501:8501 movie-recommender
```

## Notes
- The app uses TMDB to fetch poster images. Add your API key to `.streamlit/secrets.toml` as `TMDB_API_KEY` or set the `TMDB_API_KEY` environment variable.
- Poster URLs are cached in `.cache/posters_cache.json` to reduce API calls.