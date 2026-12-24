"""Search the books by meaning.

python -m core_nori.search "why do neurons fire?"
"""

import json
import sys

from core_nori import clients, config


def embed(bedrock, text):
    """Ask Titan to turn text into numbers that capture its meaning."""
    response = bedrock.invoke_model(
        modelId=config.EMBED_MODEL,
        body=json.dumps({"inputText": text, "dimensions": config.EMBED_SIZE, "normalize": True}),
    )
    return json.loads(response["body"].read())["embedding"]


def search(bedrock, database, question, how_many=5):
    """Find the passages whose meaning is closest to the question."""
    return list(
        database[config.PASSAGES].aggregate(
            [
                {
                    "$vectorSearch": {
                        "index": config.INDEX,
                        "path": "embedding",
                        "queryVector": embed(bedrock, question),
                        "numCandidates": how_many * 25,  # look at many, keep the best
                        "limit": how_many,
                    }
                },
                {"$set": {"score": {"$meta": "vectorSearchScore"}}},  # 1 is a perfect match
                {
                    # A passage only knows its book's id, so fetch that book's details.
                    "$lookup": {
                        "from": config.BOOKS,
                        "localField": "book_id",
                        "foreignField": "_id",
                        "as": "book",
                    }
                },
                {"$unwind": "$book"},  # $lookup gives a list; each passage has one book
                {
                    "$project": {
                        "_id": 0,
                        "title": "$book.title",
                        "author": "$book.author",
                        "url": "$book.url",
                        "place": 1,
                        "text": 1,
                        "score": 1,
                    }
                },
            ]
        )
    )


def main():
    question = " ".join(sys.argv[1:])
    if not question:
        raise SystemExit('Add a question, like: python -m core_nori.search "what is dopamine?"')
    found = search(clients.bedrock_client(), clients.database(), question)
    if not found:
        raise SystemExit("Nothing found. Have you run the ingestion yet?")
    for match in found:
        print(f"\n{match['title']}, {match['place']} (score {match['score']:.2f})")
        print(match["text"][:400])


if __name__ == "__main__":
    main()
