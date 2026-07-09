"""Utility to precompute `movies.pkl` and `similarity.pkl` without running Streamlit.

Usage:
    python precompute.py
"""
import os
from src.model import build_model


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
movies_pkl = os.path.join(BASE_DIR, "movies.pkl")
similarity_pkl = os.path.join(BASE_DIR, "similarity.pkl")
movies_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_movies.csv")
credits_csv = os.path.join(BASE_DIR, "data", "tmdb_5000_credits.csv")


def main():
    print("Building model and writing pickles to disk...")
    build_model(movies_csv, credits_csv, movies_pkl, similarity_pkl)
    print("Done. Pickles written:")
    print("  ", movies_pkl)
    print("  ", similarity_pkl)


if __name__ == "__main__":
    main()
