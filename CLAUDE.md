# Nori: handover

Claude Code reads this file at the start of every chat. It says what we're building, how the
person building it wants to work, and what is done. Keep "Where we are" up to date.

## What we're building

Nori is a cute agent that answers neuroscience questions from real, openly licensed books, using
RAG on AWS, for free or nearly free. It should know a wide range of neuroscience, not just basics.
The project is mainly **for learning**. `README.md` has the map, setup commands and run commands.

## How to work with me

I'm a beginner, and I want to do and understand everything myself.

- Give me **one small step at a time**, then wait until I say it worked.
- With each step, explain **why** in very simple words, as if to a child. A small story helps: a
  toy house, a robot helper, keys, a bookshelf, an open-book exam.
- You write the code, then explain it. I run the commands and click the buttons, unless I ask you
  to do it.
- Explain a new word the first time you use it.
- Now and then, ask me to explain something back in my own words.

## Secrets

- The MongoDB password lives only in `.env`. I type it in myself. Don't open or print `.env`, and
  don't ask me to paste the password into the chat.
- `.env` must never reach GitHub. `.gitignore` already blocks it, along with the books.
- I sign in to AWS myself with `aws login`. There are no AWS keys in this project.

## Where we are (25 December 2026)

Done:

- MongoDB Atlas: a free cluster called `Nori` in `Project 0`. There is one database user, which can
  read and write any database. Its name is in Atlas under Database Access, and I saved the password.
- Network access in Atlas allows my home address and also `0.0.0.0/0`, which means any address.
- The code in `data_ingestion/` and `core_nori/` is written. There is no chat agent yet, only search.
- Step 1 below is done: the project is on GitHub, with no `.env` or PDFs in it.
- uv, the AWS CLI and MongoDB Compass are installed. `.env` is filled in, and `check_setup` says both
  MongoDB and Bedrock are OK.
- All three PDFs are ingested: 3 documents in `books`, 1119 in `passages`. Search works across them.
- Scores seen so far: about 0.65 to 0.74 for good matches, 0.56 for a question about pizza. A real
  answer once scored only 0.58, so a score alone can't decide whether Nori knows something.
- Three books are in `books/`:

| Book | File | Passages |
|---|---|---|
| Introduction to Neurobiology | `Introduction_to_Neurobiology.pdf` | about 600 |
| Biological Psychology (1st edition) | `Biological_Psychology.pdf` | 453 |
| Neuroscience for Pre-Clinical Students | `Neuroscience_for_Pre-Clinical_Students.pdf` | 66 |

Tested: all 18 tests pass, and the code reads all three PDFs well. An earlier version of the
ingestion worked with a practice MongoDB and pretend embeddings.

**The website books are on hold:** both sites answer 403 to `read_website.py`. Don't disguise the
script as a browser. If we want these books later, look for a PDF download on their pages.

## Next steps, in order

1. (Done) Put the project in a GitHub repo. I want it to be **public**: Source Control > Publish to GitHub. Before the first
   commit, check that `.env` and the PDFs are not in the list of files.
2. Python 3.14 is installed. Install uv, then run `uv sync`.
3. Copy `.env.example` to `.env` and fill in `MONGODB_URI` from Atlas (Connect > Drivers).
   Explain environment variables, `.env` and `.gitignore` here.
4. Install the AWS CLI (2.32 or newer) and run `aws login`. The region is `us-east-1`.
   A root sign-in needs nothing extra. An IAM user needs the `SignInLocalDevelopmentAccess` policy.
5. `python -m data_ingestion.check_setup`
6. `python -m data_ingestion.ingest --dry-run`, which is free and sends nothing.
7. `python -m data_ingestion.ingest --book singh-neurobiology`, then try `core_nori.search`.
8. (On hold) The two website books, On Becoming a Neuroscientist and Drugs and Behavior.
9. (Done) Ingest all three PDFs.
10. Build the chat agent in `core_nori/`.

Later: once everything runs from this computer, `0.0.0.0/0` can be removed from Atlas, which is
safer. Putting Nori online as a web page was discussed, but I haven't said yes to it.

## Choices we made, and why

- **uv does everything for Python**: `uv sync` installs, `uv add` adds a package, and `uv run` goes in
  front of every `python` command, including the ones above. No `pip` or `requirements.txt`.
- **Everything runs on this computer from VS Code**, not in AWS CloudShell. An older version of Nori
  still exists in CloudShell (`~/neuro`). This project replaces it.
- **Two collections:** `books` has one document per book (title, author, license, link), and each
  document in `passages` points to its book with `book_id`. Search joins them with `$lookup`.
- **MongoDB Atlas Free** stores the passages. Its limit is 512 MB, so ingestion stops at 450 MB.
- **Titan Text Embeddings V2 with 512 numbers** turns text into meaning. Fewer numbers means more
  passages fit. Embedding the first book costs under one cent.
- **Passages are 1500 characters with 200 repeated**, so an idea cut in half still appears whole.
- **Each book covers a different side of neuroscience**, and its license allows reuse with credit.
  Most are non-commercial. Details are in `data_ingestion/books.toml`.
- **Books we decided not to use:** Kandel, Purves and Bear are copyrighted. OpenStax doesn't allow
  its books in AI tools. The newer edition of Biological Psychology is on a site that blocks AI
  crawlers.
- **Spare book** if we want more: Introduction to Neuroscience by Valerie Hedges.

## Known rough edge

About 67 passages of Biological Psychology are only lists of references. They may show up in
searches, so filtering them out would be a nice early improvement.
