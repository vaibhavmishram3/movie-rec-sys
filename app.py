import streamlit as st
import pickle
import pandas as pd
import os
import ast
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.fetch_poster import fetch_poster

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
movies_pkl = os.path.join(BASE_DIR, 'movies.pkl')
similarity_pkl = os.path.join(BASE_DIR, 'similarity.pkl')

@st.cache_resource
def load_model():
    if os.path.exists(movies_pkl) and os.path.exists(similarity_pkl):
        movies = pickle.load(open(movies_pkl, 'rb'))
        similarity = pickle.load(open(similarity_pkl, 'rb'))
    else:
        st.info("Building model for first time... please wait ⏳")
        movies, similarity = build_model()
        pickle.dump(movies, open(movies_pkl, 'wb'))
        pickle.dump(similarity, open(similarity_pkl, 'wb'))
    return movies, similarity

def build_model():
    df = pd.read_csv(os.path.join(BASE_DIR, 'data/tmdb_5000_movies.csv'))
    credits = pd.read_csv(os.path.join(BASE_DIR, 'data/tmdb_5000_credits.csv'))
    df = df.merge(credits, on='title')
    df = df[['movie_id','title','overview','genres','keywords','cast','crew']]

    def extract(obj):
        return [i['name'] for i in ast.literal_eval(obj)]
    def director(obj):
        return [i['name'] for i in ast.literal_eval(obj) if i['job']=='Director']
    def collapse(lst):
        return [i.replace(" ","") for i in lst]

    df['genres']   = df['genres'].apply(extract).apply(collapse)
    df['keywords'] = df['keywords'].apply(extract).apply(collapse)
    df['cast']     = df['cast'].apply(lambda x: collapse(extract(x)[:3]))
    df['crew']     = df['crew'].apply(director).apply(collapse)
    df['overview'] = df['overview'].fillna('').apply(lambda x: x.split())
    df['tags']     = (df['overview'] + df['genres'] +
                      df['keywords'] + df['cast'] + df['crew'])
    df['tags']     = df['tags'].apply(lambda x: " ".join(x).lower())

    new_df = df[['movie_id','title','tags']]
    tfidf = TfidfVectorizer(max_features=5000, stop_words='english')
    vectors = tfidf.fit_transform(new_df['tags']).toarray()
    similarity = cosine_similarity(vectors)
    return new_df, similarity

movies, similarity = load_model()