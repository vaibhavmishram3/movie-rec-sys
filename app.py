import streamlit as st
import pickle
import pandas as pd
import numpy as np
import os
import ast
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.fetch_poster import fetch_poster

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
movies_pkl    = os.path.join(BASE_DIR, 'movies.pkl')
similarity_pkl = os.path.join(BASE_DIR, 'similarity.pkl')

# ── Helper functions ──────────────────────────────────────────
def extract_names(obj):
    try:
        return [i['name'] for i in ast.literal_eval(obj)]
    except:
        return []

def extract_director(obj):
    try:
        return [i['name'] for i in ast.literal_eval(obj)
                if i['job'] == 'Director']
    except:
        return []

def top3_cast(obj):
    try:
        return [i['name'] for i in ast.literal_eval(obj)][:3]
    except:
        return []

def collapse(lst):
    return [i.replace(" ", "") for i in lst]

# ── Build model ───────────────────────────────────────────────
@st.cache_resource
def load_model():
    if os.path.exists(movies_pkl) and os.path.exists(similarity_pkl):
        movies     = pickle.load(open(movies_pkl,     'rb'))
        similarity = pickle.load(open(similarity_pkl, 'rb'))
        return movies, similarity

    with st.spinner("Building model for the first time... please wait ⏳"):
        movies_path  = os.path.join(BASE_DIR, 'data', 'tmdb_5000_movies.csv')
        credits_path = os.path.join(BASE_DIR, 'data', 'tmdb_5000_credits.csv')

        df      = pd.read_csv(movies_path)
        credits = pd.read_csv(credits_path)
        df      = df.merge(credits, on='title')
        df      = df[['movie_id','title','overview',
                       'genres','keywords','cast','crew']]

        df['genres']   = df['genres'].apply(extract_names).apply(collapse)
        df['keywords'] = df['keywords'].apply(extract_names).apply(collapse)
        df['cast']     = df['cast'].apply(top3_cast).apply(collapse)
        df['crew']     = df['crew'].apply(extract_director).apply(collapse)
        df['overview'] = df['overview'].fillna('').apply(lambda x: x.split())

        df['tags'] = (df['overview'] + df['genres'] +
                      df['keywords'] + df['cast']   + df['crew'])
        df['tags'] = df['tags'].apply(lambda x: " ".join(x).lower())

        new_df = df[['movie_id', 'title', 'tags']].reset_index(drop=True)

        tfidf      = TfidfVectorizer(max_features=5000, stop_words='english')
        vectors    = tfidf.fit_transform(new_df['tags']).toarray()
        similarity = cosine_similarity(vectors)

        pickle.dump(new_df,     open(movies_pkl,     'wb'))
        pickle.dump(similarity, open(similarity_pkl, 'wb'))

        return new_df, similarity

# ── Recommend function ────────────────────────────────────────
def recommend(movie, movies, similarity):
    index     = movies[movies['title'] == movie].index[0]
    distances = similarity[index]
    movie_list = sorted(
        list(enumerate(distances)),
        reverse=True,
        key=lambda x: x[1]
    )[1:6]

    names, posters = [], []
    for i in movie_list:
        movie_id = movies.iloc[i[0]].movie_id
        names.append(movies.iloc[i[0]].title)
        posters.append(fetch_poster(movie_id))
    return names, posters

# ── UI ────────────────────────────────────────────────────────
st.set_page_config(page_title="🎬 Movie Recommender", layout="wide")
st.title("🎬 Movie Recommendation System")
st.markdown("Select a movie and get 5 similar recommendations with posters!")

movies, similarity = load_model()

selected = st.selectbox("🔍 Select a Movie", movies['title'].values)

if st.button("Recommend 🎯"):
    names, posters = recommend(selected, movies, similarity)

    cols = st.columns(5)
    for idx, col in enumerate(cols):
        with col:
            st.image(posters[idx])
            st.caption(names[idx])