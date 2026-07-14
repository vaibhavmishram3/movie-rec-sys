import streamlit as st
import os
import json
import ast
import pandas as pd
import io
from src.fetch_poster import fetch_poster
from src.model import load_model, recommend, extract_names, extract_director, top3_cast
from src.tmdb import fetch_trailer_url

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
movies_pkl = os.path.join(BASE_DIR, "movies.pkl")
similarity_pkl = os.path.join(BASE_DIR, "similarity.pkl")
SELECTED_POSTER_WIDTH = 320
RECOMMENDATION_POSTER_WIDTH = 240


@st.cache_resource
def get_model():
    movies_path = os.path.join(BASE_DIR, "data", "tmdb_5000_movies.csv")
    credits_path = os.path.join(BASE_DIR, "data", "tmdb_5000_credits.csv")
    return load_model(movies_pkl, similarity_pkl, movies_path, credits_path)


# ── UI ────────────────────────────────────────────────────────
st.set_page_config(page_title="🎬 Movie Recommender", layout="wide")
st.title("🎬 Movie Recommendation System")
st.markdown("Select a movie and get 5 similar recommendations with posters!")

st.markdown(
    """
    <style>
    .main .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2rem;
    }

    @media (max-width: 900px) {
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }
    }

    @media (max-width: 640px) {
        button[kind="primary"],
        button[kind="secondary"] {
            width: 100%;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

movies, similarity = get_model()

selected = st.selectbox("🔍 Select a Movie", movies["title"].values)

# --- Filters: genre, year, sort ------------------------------------
full_df = None
try:
    movies_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_movies.csv")
    credits_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_credits.csv")
    df = pd.read_csv(movies_csv)
    credits = pd.read_csv(credits_csv)
    full_df = df.merge(credits, on="title")
    # extract genres list
    all_genres = set()
    for g in full_df["genres"].dropna().unique():
        try:
            names = extract_names(g)
            for n in names:
                all_genres.add(n)
        except Exception:
            continue
    all_genres = sorted(all_genres)
except Exception:
    all_genres = []

with st.sidebar.expander("Filters"):
    genre_filter = st.multiselect("Filter by genre", options=all_genres)
    try:
        years = pd.to_datetime(full_df["release_date"], errors="coerce").dt.year.dropna().astype(int)
        yr_min, yr_max = int(years.min()), int(years.max())
    except Exception:
        yr_min, yr_max = 1900, 2025
    year_range = st.slider("Release year", min_value=yr_min, max_value=yr_max, value=(yr_min, yr_max))
    sort_by = st.selectbox("Sort recommendations by", options=["Similarity", "Rating", "Popularity"], index=0)


# --- Favorites (session + on-disk) ---------------------------------
FAV_FILE = os.path.join(BASE_DIR, "favorites.json")
if "favorites" not in st.session_state:
    # load from disk if available
    try:
        with open(FAV_FILE, "r", encoding="utf-8") as f:
            st.session_state.favorites = json.load(f)
    except Exception:
        st.session_state.favorites = []

def save_favorites():
    try:
        with open(FAV_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.favorites, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

with st.sidebar:
    st.header("⭐ Favorites")
    if st.session_state.favorites:
        for t in st.session_state.favorites:
            st.write(t)
        if st.button("Clear favorites"):
            st.session_state.favorites = []
            save_favorites()
            st.rerun()
    else:
        st.info("No favorites yet — add one from the main view")

# Show details for the selected movie by reading the source CSVs on demand
def get_movie_details(movie_id):
    movies_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_movies.csv")
    credits_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_credits.csv")
    try:
        df = pd.read_csv(movies_csv)
        credits = pd.read_csv(credits_csv)
        full = df.merge(credits, on="title")
        row = full[full["movie_id"] == movie_id].iloc[0]
    except Exception:
        return {}

    details = {
        "title": row.get("title", ""),
        "overview": row.get("overview", ""),
        "genres": extract_names(row.get("genres", "[]")),
        "cast": top3_cast(row.get("cast", "[]")),
        "director": extract_director(row.get("crew", "[]")),
        "release_date": row.get("release_date", ""),
        "vote_average": row.get("vote_average", ""),
    }
    return details


# Initialize session state for persistence
if "recommendations" not in st.session_state:
    st.session_state.recommendations = None

if "current_selected" not in st.session_state:
    st.session_state.current_selected = selected

# If the selected movie changes, clear old recommendations
if st.session_state.current_selected != selected:
    st.session_state.current_selected = selected
    st.session_state.recommendations = None


# Trigger recommendation
if st.button("Recommend 🎯"):
    # Request extra candidates so filters can be applied client-side
    names, posters = recommend(selected, movies, similarity, fetch_poster_func=fetch_poster, top_n=20)
    st.session_state.recommendations = {
        "selected_movie": selected,
        "names": names,
        "posters": posters
    }

# Render recommendations if they exist in session state
if st.session_state.recommendations is not None:
    rec_data = st.session_state.recommendations
    rec_selected = rec_data["selected_movie"]
    rec_names = rec_data["names"]
    rec_posters = rec_data["posters"]

    # Get selected movie id and details
    sel_id = int(movies[movies["title"] == rec_selected].movie_id.iloc[0])
    details = get_movie_details(sel_id)

    st.subheader(rec_selected)
    poster_bytes = fetch_poster(sel_id)
    if isinstance(poster_bytes, (bytes, bytearray)):
        st.image(io.BytesIO(poster_bytes), width=SELECTED_POSTER_WIDTH)
        st.download_button(
            "Download Poster",
            data=poster_bytes,
            file_name=f"{rec_selected}.png",
            key=f"download_selected_{sel_id}",
        )
    else:
        st.image(poster_bytes, width=SELECTED_POSTER_WIDTH)

    st.markdown(f"**Overview**\n\n{details.get('overview','')}")
    st.markdown(f"**Genres**: {', '.join(details.get('genres', []))}")
    st.markdown(f"**Director**: {', '.join(details.get('director', []))}")
    st.markdown(f"**Top Cast**: {', '.join(details.get('cast', []))}")
    st.markdown(f"**Release Date**: {details.get('release_date','')}")
    st.markdown(f"**Rating**: {details.get('vote_average','')}")

    if st.button("Add to favorites"):
        if rec_selected not in st.session_state.favorites:
            st.session_state.favorites.append(rec_selected)
            save_favorites()
            st.success(f"Added {rec_selected} to favorites!")
            st.rerun()
        else:
            st.info("Already in favorites")

    st.markdown("---")

    # Apply filters and optional sorting to candidate recommendations
    candidates = []
    for idx, title in enumerate(rec_names):
        try:
            rec_row = full_df[full_df["title"] == title].iloc[0]
            rec_id = int(rec_row.movie_id)
            rec_year = pd.to_datetime(rec_row.get("release_date", ""), errors="coerce").year
            rec_genres = extract_names(rec_row.get("genres", "[]"))
            rec_rating = rec_row.get("vote_average", 0)
            rec_pop = rec_row.get("popularity", 0)
        except Exception:
            # fallback to movies.pkl lookup
            try:
                rec_id = int(movies[movies["title"] == title].movie_id.iloc[0])
            except Exception:
                continue
            rec_year = None
            rec_genres = []
            rec_rating = 0
            rec_pop = 0

        # filter by genre
        if genre_filter:
            if not any(g in rec_genres for g in genre_filter):
                continue

        # filter by year
        if rec_year is not None:
            if not (year_range[0] <= int(rec_year) <= year_range[1]):
                continue

        candidates.append({
            "title": title,
            "id": rec_id,
            "poster": rec_posters[idx],
            "rating": rec_rating,
            "popularity": rec_pop,
        })

    # apply sorting
    if sort_by == "Rating":
        candidates = sorted(candidates, key=lambda x: x["rating"], reverse=True)
    elif sort_by == "Popularity":
        candidates = sorted(candidates, key=lambda x: x["popularity"], reverse=True)

    # limit to 5 displayed
    display = candidates[:5]

    for idx, item in enumerate(display):
        img = item["poster"]
        title = item["title"]
        rec_id = item["id"]

        st.markdown(f"### {title}")

        # If fetch_poster returned raw bytes, wrap in BytesIO for st.image
        if isinstance(img, (bytes, bytearray)):
            img_buf = io.BytesIO(img)
            st.image(img_buf, width=RECOMMENDATION_POSTER_WIDTH)
            st.download_button(
                "Download",
                data=img,
                file_name=f"{title}.png",
                key=f"download_rec_{rec_id}_{idx}",
            )
        else:
            st.image(img, width=RECOMMENDATION_POSTER_WIDTH)

        # Trailer button
        if st.button("Show Trailer", key=f"trailer_{rec_id}_{idx}"):
            url = fetch_trailer_url(rec_id)
            if url:
                st.video(url)
            else:
                st.info("Trailer not available")

        if idx < len(display) - 1:
            st.markdown("---")