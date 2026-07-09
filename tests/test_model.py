from src.model import recommend
import pandas as pd
import numpy as np


def test_recommend_basic():
    # create a tiny movies dataframe
    movies = pd.DataFrame({
        "movie_id": [1, 2, 3],
        "title": ["A", "B", "C"],
    })

    # similarity matrix where B is most similar to A, then C
    similarity = np.array([
        [1.0, 0.9, 0.5],
        [0.9, 1.0, 0.2],
        [0.5, 0.2, 1.0],
    ])

    def fake_fetch(id):
        return f"url_{id}"

    names, posters = recommend("A", movies, similarity, fetch_poster_func=fake_fetch, top_n=2)
    assert names == ["B", "C"]
    assert posters == ["url_2", "url_3"]
