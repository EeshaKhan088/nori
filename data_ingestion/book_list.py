"""Reads books.toml, the list of books Nori learns from."""

import tomllib
from pathlib import Path

BOOK_LIST = Path(__file__).parent / "books.toml"


def load(only=None):
    books = tomllib.loads(BOOK_LIST.read_text(encoding="utf-8"))["book"]
    if only is None:
        return books
    chosen = [book for book in books if book["id"] == only]
    if not chosen:
        ids = ", ".join(book["id"] for book in books)
        raise SystemExit(f"There's no book called {only}. Choose from: {ids}")
    return chosen
