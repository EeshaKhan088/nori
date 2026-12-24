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
- Three books are in `books/`:

| Book | File | Passages |
|---|---|---|
| Introduction to Neurobiology | `Introduction_to_Neurobiology.pdf` | about 600 |
| Biological Psychology (1st edition) | `Biological_Psychology.pdf` | 453 |
| Neuroscience for Pre-Clinical Students | `Neuroscience_for_Pre-Clinical_Students.pdf` | 66 |

Tested: all 17 tests pass, and the code reads all three PDFs well. An earlier version of the
ingestion worked with a practice MongoDB and pretend embeddings.

**Not tested yet:** the real Atlas cluster, real Bedrock, and `read_website.py` on the live
websites. Expect small surprises the first time each one runs.

## Next steps, in order

1. Put the project in a **private** GitHub repo: Source Control > Publish to GitHub. Before the first
   commit, check that `.env` and the PDFs are not in the list of files.
2. Check for Python 3.11 or newer, make `.venv`, and install `requirements.txt`.
3. Copy `.env.example` to `.env` and fill in `MONGODB_URI` from Atlas (Connect > Drivers).
   Explain environment variables, `.env` and `.gitignore` here.
4. Install the AWS CLI (2.32 or newer) and run `aws login`. The region is `us-east-1`.
   A root sign-in needs nothing extra. An IAM user needs the `SignInLocalDevelopmentAccess` policy.
5. `python -m data_ingestion.check_setup`
6. `python -m data_ingestion.ingest --dry-run`, which is free and sends nothing.
7. `python -m data_ingestion.ingest --book singh-neurobiology`, then try `core_nori.search`.
8. `python -m data_ingestion.read_website` saves the last two books, On Becoming a Neuroscientist
   and Drugs and Behavior. They only exist as websites. It takes about 10 minutes.
9. Ingest the other four books.
10. Build the chat agent in `core_nori/`.

Later: once everything runs from this computer, `0.0.0.0/0` can be removed from Atlas, which is
safer. Putting Nori online as a web page was discussed, but I haven't said yes to it.

## Choices we made, and why

- **Everything runs on this computer from VS Code**, not in AWS CloudShell. An older version of Nori
  still exists in CloudShell (`~/neuro`). This project replaces it.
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
