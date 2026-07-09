import os
import pickle
import pandas as pd
import ast
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def extract_names(obj):
    try:
        return [i["name"] for i in ast.literal_eval(obj)]
    except Exception:
        return []


def extract_director(obj):
    try:
        return [i["name"] for i in ast.literal_eval(obj) if i.get("job") == "Director"]
    except Exception:
        return []


def top3_cast(obj):
    try:
        return [i["name"] for i in ast.literal_eval(obj)][:3]
    except Exception:
        return []


def collapse(lst):
    return [i.replace(" ", "") for i in lst]


def build_model(movies_csv, credits_csv, movies_pkl, similarity_pkl, max_features=5000):
    """Builds the dataset and similarity matrix and writes pickles to disk."""
    df = pd.read_csv(movies_csv)
    credits = pd.read_csv(credits_csv)
    df = df.merge(credits, on="title")
    df = df[["movie_id", "title", "overview", "genres", "keywords", "cast", "crew"]]

    df["genres"] = df["genres"].apply(extract_names).apply(collapse)
    df["keywords"] = df["keywords"].apply(extract_names).apply(collapse)
    df["cast"] = df["cast"].apply(top3_cast).apply(collapse)
    df["crew"] = df["crew"].apply(extract_director).apply(collapse)
    df["overview"] = df["overview"].fillna("").apply(lambda x: x.split())

    df["tags"] = (df["overview"] + df["genres"] + df["keywords"] + df["cast"] + df["crew"]) 
    df["tags"] = df["tags"].apply(lambda x: " ".join(x).lower())

    new_df = df[["movie_id", "title", "tags"]].reset_index(drop=True)

    tfidf = TfidfVectorizer(max_features=max_features, stop_words="english")
    vectors = tfidf.fit_transform(new_df["tags"]).toarray()
    similarity = cosine_similarity(vectors)

    pickle.dump(new_df, open(movies_pkl, "wb"))
    pickle.dump(similarity, open(similarity_pkl, "wb"))

    return new_df, similarity


def load_model(movies_pkl, similarity_pkl, movies_csv=None, credits_csv=None):
    """Load model from pickles if available, otherwise build from CSVs.

    If pickles are not present, `movies_csv` and `credits_csv` must be provided.
    """
    if os.path.exists(movies_pkl) and os.path.exists(similarity_pkl):
        movies = pickle.load(open(movies_pkl, "rb"))
        similarity = pickle.load(open(similarity_pkl, "rb"))
        return movies, similarity

    if not movies_csv or not credits_csv:
        raise ValueError("CSV paths required to build the model when pickles are missing")

    return build_model(movies_csv, credits_csv, movies_pkl, similarity_pkl)


def recommend(movie, movies, similarity, fetch_poster_func=None, top_n=5):
    """Return a list of recommended movie titles and optionally poster URLs.

    If `fetch_poster_func` is provided it will be called with `movie_id` to
    obtain poster URLs for each recommended movie.
    """
    if movie not in movies["title"].values:
        return [], [] if fetch_poster_func else []

    index = movies[movies["title"] == movie].index[0]
    distances = similarity[index]
    movie_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1 : top_n + 1]

    names = []
    posters = []
    for i in movie_list:
        movie_id = movies.iloc[i[0]].movie_id
        names.append(movies.iloc[i[0]].title)
        if fetch_poster_func:
            posters.append(fetch_poster_func(movie_id))

    return (names, posters) if fetch_poster_func else names
