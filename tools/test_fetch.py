import os
import sys

# Ensure repo root is on sys.path
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.fetch_poster import fetch_poster

TEST_IDS = [272, 414, 2661, 19995]

for id in TEST_IDS:
    url = fetch_poster(id)
    print(id, url)
