# Nori

A cute agent that answers neuroscience questions from real, openly licensed books.
It uses RAG: find the right passages first, then answer from them.

## How it fits together

```
books/       ->  data_ingestion  ->  MongoDB Atlas  ->  core_nori  ->  answers
                 (cut into           (stores and         (searches,
                  passages, embed     searches by         and later
                  with Bedrock)       meaning)            chats)
```

| Folder | What it does |
|---|---|
| `data_ingestion/` | Reads the books, cuts them up, embeds them, stores them in MongoDB |
| `core_nori/` | Settings, connections and search. The chat agent comes next |
| `books/` | Your books. They stay on your computer |
| `tests/` | Checks that the text handling works |

## Setup (Mac)

You need [uv](https://docs.astral.sh/uv/), Python 3.11 or newer, Git, and the AWS CLI 2.32 or newer.

```
uv sync
cp .env.example .env
```

1. Open `.env` and fill in `MONGODB_URI`. If your password has symbols such as `@`, `/` or `#`,
   they must be [percent-encoded](https://www.mongodb.com/docs/atlas/troubleshoot-connection/).
2. Sign in to AWS with `aws login`. It opens your browser and lasts up to 12 hours.
3. Put the PDFs in `books/`, named as in `data_ingestion/books.toml`. Two of the books only exist as
   websites, so a script saves those (first command below).

## Run it

```
uv run python -m data_ingestion.read_website             save the website books, about 10 minutes
uv run python -m data_ingestion.check_setup              can we reach MongoDB and Bedrock?
uv run python -m data_ingestion.ingest --dry-run         read and count only, free
uv run python -m data_ingestion.ingest                   put the books into MongoDB
uv run python -m core_nori.search "why do neurons fire?" try a search
uv run python -m pytest                                  run the tests
```

## Secrets

- **Environment variables** are settings a program reads when it starts, instead of having them
  written in the code.
- **`.env`** is the file where we keep them. It holds your MongoDB password, so it never leaves
  your computer.
- **`.env.example`** is the same file with the values blanked out. It goes to GitHub so others know
  what to fill in.
- **`.gitignore`** lists the files Git must never upload: `.env`, the books, and temporary files.

If a password ever does reach GitHub, change it in Atlas. Deleting the file isn't enough, because
Git remembers old versions.

## Books

The details and licenses are in `data_ingestion/books.toml`. Most are non-commercial, so credit the
authors and don't sell what you build from them.
