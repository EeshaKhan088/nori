"""Save a free book that only exists as a website, so Nori can read it like the PDFs.

    python -m data_ingestion.read_website                       every website book
    python -m data_ingestion.read_website --book quock-drugs    just one

Each book becomes one text file in the books folder. It works on Pressbooks sites,
follows the site's rules for programs, and waits a second between pages.
"""

import argparse
import re
import time
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter, Retry

from core_nori import config
from data_ingestion import book_list

NAME = "nori-learning-project"  # who we say we are when we visit a site
WAIT = 1  # seconds between pages, to be polite
BLOCKS = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "figcaption", "blockquote", "div"]


def open_session():
    session = requests.Session()
    session.headers["User-Agent"] = NAME
    retry = Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def get(session, url):
    response = session.get(url, timeout=30)
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.text


def load_rules(session, url):
    """Sites say in robots.txt which pages programs may visit."""
    rules = RobotFileParser()
    site = re.match(r"https?://[^/]+", url)[0]
    rules.parse(get(session, f"{site}/robots.txt").splitlines())
    return rules


def find_chapters(html):
    """Read the table of contents. Returns (title, address) for each chapter, in order."""
    chapters = {}
    for link in BeautifulSoup(html, "html.parser").select('.toc a[href*="/chapter/"]'):
        address = link["href"].split("#")[0]  # "#..." points inside a page we already have
        chapters.setdefault(address, " ".join(link.get_text().split()))
    return [(title, address) for address, title in chapters.items()]


def chapter_text(html):
    """Keep the words of a chapter and drop the menus, pictures and code around it."""
    content = BeautifulSoup(html, "html.parser").select_one("#content section")
    if content is None:
        return ""
    for unwanted in content.select("header, script, style, nav, iframe, form"):
        unwanted.decompose()
    for cell in content.select("td, th"):
        cell.append(" ")
    for block in content.find_all(BLOCKS):
        block.append("\n")
    lines = (" ".join(line.split()) for line in content.get_text().splitlines())
    return "\n".join(line for line in lines if line)


def save_book(book):
    session = open_session()
    rules = load_rules(session, book["url"])
    chapters = find_chapters(get(session, book["url"]))
    if not chapters:
        raise SystemExit(f"No chapters found at {book['url']}")

    parts = [f"# {book['title']}\n{book['author']}, {book['license']}\n{book['url']}\n"]
    for number, (title, address) in enumerate(chapters, start=1):
        if not rules.can_fetch(NAME, address):
            print(f"   {number}/{len(chapters)} skipped, the site doesn't allow it: {title}")
            continue
        time.sleep(WAIT)
        parts.append(f"## {title}\n{chapter_text(get(session, address))}\n")
        print(f"   {number}/{len(chapters)} {title}")
    # Written only at the end, so a half-finished book never looks finished.
    (config.ROOT / "books" / book["file"]).write_text("\n".join(parts), encoding="utf-8")


def read_chapters(path):
    """Open a saved book. Returns (chapter title, text) pairs."""
    chapters = []
    for part in path.read_text(encoding="utf-8").split("\n## ")[1:]:
        title, _, text = part.partition("\n")
        chapters.append((title, text))
    return chapters


def main():
    parser = argparse.ArgumentParser(description="Save website books as text files.")
    parser.add_argument("--book", help="the id of one book in books.toml")
    args = parser.parse_args()

    websites = [book for book in book_list.load(args.book) if book["file"].endswith(".md")]
    if not websites:
        raise SystemExit("That book is a PDF. Download it from its page instead.")
    for book in websites:
        print(book["title"])
        if (config.ROOT / "books" / book["file"]).exists():
            print("   already saved. To get it again, delete the file first.")
            continue
        save_book(book)
        print(f"   saved as books/{book['file']}")


if __name__ == "__main__":
    main()
