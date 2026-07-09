"""Prefetch poster images for all movies in `movies.pkl` in parallel.

This uses `src.fetch_poster.fetch_poster` which already caches images to
.cache/posters/. Run after `precompute.py` to warm the poster cache.

Usage:
    python precompute_posters.py --workers 8
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

# Ensure src is importable
import sys
ROOT = os.path.abspath(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pickle
from src.fetch_poster import fetch_poster


def load_movies(pkl_path):
    with open(pkl_path, "rb") as f:
        return pickle.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    movies_pkl = os.path.join(base, "movies.pkl")
    if not os.path.exists(movies_pkl):
        print("movies.pkl not found. Run `python precompute.py` first.")
        return

    movies = load_movies(movies_pkl)
    ids = movies["movie_id"].tolist()

    total = len(ids)
    print(f"Prefetching {total} posters with {args.workers} workers...")
    done = 0
    failed = 0
    futures = {}
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = {ex.submit(fetch_poster, mid): mid for mid in ids}
            for fut in as_completed(futures):
                mid = futures[fut]
                try:
                    _ = fut.result()
                    done += 1
                except Exception as e:
                    failed += 1
                    print(f"failed {mid}: {e}")

                # simple progress output
                if done % 100 == 0 or done + failed == total:
                    print(f"progress: {done}/{total} done, {failed} failed")
    except KeyboardInterrupt:
        print("Interrupted — cancelling remaining downloads...")
        # attempt to cancel pending futures
        for f in futures:
            if not f.done():
                try:
                    f.cancel()
                except Exception:
                    pass

    print(f"Prefetch complete (done={done}, failed={failed}).")


if __name__ == "__main__":
    main()
