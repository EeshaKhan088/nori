"""Settings shared by every script. Secrets come from .env, never from here."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")

# Turns text into a list of numbers (an "embedding") so we can search by meaning.
EMBED_MODEL = "amazon.titan-embed-text-v2:0"
EMBED_SIZE = 512  # numbers per passage; fewer means more passages fit for free

# Where the passages live in MongoDB.
DATABASE = "nori"
PASSAGES = "passages"  # one document per passage
BOOKS = "books"  # one document per book: title, author, license, link
INDEX = "by_meaning"  # the index that lets MongoDB search by meaning


def mongodb_uri():
    uri = os.environ.get("MONGODB_URI", "")
    if not uri or "USERNAME:PASSWORD" in uri:
        raise SystemExit("MONGODB_URI is missing. Copy .env.example to .env and fill it in.")
    return uri
