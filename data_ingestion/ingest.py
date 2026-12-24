"""Put the books into MongoDB: read, cut into passages, embed, store.

    python -m data_ingestion.ingest --dry-run                 only read and count: free
    python -m data_ingestion.ingest                           every book in books.toml
    python -m data_ingestion.ingest --book singh-neurobiology just one

It's safe to run again. It only sends passages that are new or changed.
"""

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor

from bson.binary import Binary, BinaryVectorDtype
from pymongo import ReplaceOne
from pymongo.operations import SearchIndexModel

from core_nori import clients, config, search
from data_ingestion import book_list, read_pdf, read_website

BOOKS = config.ROOT / "books"
BATCH = 50
SPACE_LIMIT = 450  # megabytes; MongoDB's free plan stops at 512
PRICE = 0.02 / 1_000_000  # dollars per token for Titan V2; check AWS for today's price


def read_book(path):
    """PDFs come as numbered pages, saved websites as named chapters."""
    if path.suffix == ".pdf":
        return read_pdf.read_book(path)
    return [
        {"place": title, "text": piece["text"]}
        for title, text in read_website.read_chapters(path)
        for piece in read_pdf.split_passages([(title, text)])
    ]


def make_book_card(book):
    """The book's details, stored once. Its passages point here with book_id."""
    return {"_id": book["id"], **{key: book[key] for key in ("title", "author", "license", "url")}}


def make_passages(book):
    """Read one book and label every passage with its book's id."""
    passages = [
        {"_id": f"{book['id']}/{number}", "book_id": book["id"], **piece}
        for number, piece in enumerate(read_book(BOOKS / book["file"]))
    ]
    for passage in passages:
        passage["fingerprint"] = fingerprint(book["title"], passage)
    return passages


def fingerprint(title, passage):
    """A short code that changes if the passage, or the way we embed it, does."""
    parts = [title, passage, config.EMBED_MODEL, config.EMBED_SIZE]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def add_embedding(bedrock, title, passage):
    # The title goes in too, so its words count when we search.
    numbers = search.embed(bedrock, f"{title}\n{passage['text']}")
    # A compact format: 4 bytes a number instead of about 11.
    return {**passage, "embedding": Binary.from_vector(numbers, BinaryVectorDtype.FLOAT32)}


def store_book(bedrock, database, book, passages):
    """Send only what's new, then remove passages this book no longer has."""
    # The book goes first, so a passage never points to a book that isn't there.
    card = make_book_card(book)
    database[config.BOOKS].replace_one({"_id": card["_id"]}, card, upsert=True)

    collection = database[config.PASSAGES]
    stored = {
        row["_id"]: row.get("fingerprint")
        for row in collection.find({"book_id": book["id"]}, {"fingerprint": 1})
    }
    new = [p for p in passages if stored.get(p["_id"]) != p["fingerprint"]]
    print(f"   {len(new)} new or changed passages to send")

    with ThreadPoolExecutor(4) as pool:
        for start in range(0, len(new), BATCH):
            used = database.command("dbStats", scale=1_000_000)
            if used["dataSize"] + used["indexSize"] > SPACE_LIMIT:
                raise SystemExit("MongoDB's free space is nearly full, so I stopped.")
            group = new[start : start + BATCH]
            ready = pool.map(lambda p: add_embedding(bedrock, book["title"], p), group)
            collection.bulk_write([ReplaceOne({"_id": p["_id"]}, p, upsert=True) for p in ready])
            print(f"   {start + len(group)}/{len(new)}")

    old = sorted(set(stored) - {p["_id"] for p in passages})
    if old:
        collection.delete_many({"_id": {"$in": old}})
        print(f"   removed {len(old)} old passages")


def make_index(collection):
    """Ask MongoDB to build its search-by-meaning index, and wait until it's ready."""
    if not list(collection.list_search_indexes(config.INDEX)):
        collection.create_search_index(
            SearchIndexModel(
                name=config.INDEX,
                type="vectorSearch",
                definition={
                    "fields": [
                        {
                            "type": "vector",
                            "path": "embedding",
                            "numDimensions": config.EMBED_SIZE,
                            "similarity": "cosine",  # compare direction, i.e. meaning
                        }
                    ]
                },
            )
        )
    print("Waiting for MongoDB to build the search index...")
    for _ in range(120):
        index = next(iter(collection.list_search_indexes(config.INDEX)), None)
        if index and index.get("queryable"):
            return
        time.sleep(5)
    raise SystemExit("The index is taking a while. Check it in Atlas, then run this again.")


def main():
    parser = argparse.ArgumentParser(description="Put the books into MongoDB.")
    parser.add_argument("--dry-run", action="store_true", help="only read and count")
    parser.add_argument("--book", help="the id of one book in books.toml")
    args = parser.parse_args()

    ready = []
    for book in book_list.load(args.book):
        print(book["title"])
        if not (BOOKS / book["file"]).exists():
            print(f"   skipped: books/{book['file']} isn't there")
            continue
        passages = make_passages(book)
        if not passages:
            print("   skipped: no text found, so it may be scanned pictures")
            continue
        tokens = sum(len(p["text"]) for p in passages) / 4  # roughly 4 letters a token
        print(f"   {len(passages)} passages, about ${tokens * PRICE:.3f} to embed")
        ready.append((book, passages))

    if not ready:
        raise SystemExit("There are no books to ingest yet. Put them in the books folder.")
    if args.dry_run:
        sample = ready[0][1][len(ready[0][1]) // 2]
        print(f"\nA passage from the middle, {sample['place']}:\n{sample['text']}")
        print("\nThat was a dry run: nothing was sent.")
        return

    bedrock, database = clients.bedrock_client(), clients.database()
    for book, passages in ready:
        print(f"Storing {book['title']}")
        store_book(bedrock, database, book, passages)
    collection = database[config.PASSAGES]
    make_index(collection)
    print(f"Done! Nori's library holds {collection.count_documents({})} passages.")


if __name__ == "__main__":
    main()
