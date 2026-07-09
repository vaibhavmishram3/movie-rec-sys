import streamlit as st
import os
from src.fetch_poster import fetch_poster
from src.model import load_model, recommend

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
movies_pkl = os.path.join(BASE_DIR, "movies.pkl")
similarity_pkl = os.path.join(BASE_DIR, "similarity.pkl")


@st.cache_resource
def get_model():
    movies_path = os.path.join(BASE_DIR, "data", "tmdb_5000_movies.csv")
    credits_path = os.path.join(BASE_DIR, "data", "tmdb_5000_credits.csv")
    return load_model(movies_pkl, similarity_pkl, movies_path, credits_path)


# ── UI ────────────────────────────────────────────────────────
st.set_page_config(page_title="🎬 Movie Recommender", layout="wide")
st.title("🎬 Movie Recommendation System")
st.markdown("Select a movie and get 5 similar recommendations with posters!")

movies, similarity = get_model()

selected = st.selectbox("🔍 Select a Movie", movies["title"].values)

if st.button("Recommend 🎯"):
    names, posters = recommend(selected, movies, similarity, fetch_poster_func=fetch_poster)

    import io

    cols = st.columns(5)
    for idx, col in enumerate(cols):
        with col:
            img = posters[idx]
            # If fetch_poster returned raw bytes, wrap in BytesIO for st.image
            if isinstance(img, (bytes, bytearray)):
                img = io.BytesIO(img)
            st.image(img)
            st.caption(names[idx])