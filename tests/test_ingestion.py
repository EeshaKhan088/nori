import pytest

from core_nori import config
from data_ingestion import book_list, ingest, read_pdf, read_website


def test_headers_and_page_numbers_are_removed():
    pages = [(n, f"My Book\nfact number {n} is here\n{n}") for n in range(1, 11)]
    assert read_pdf.remove_headers(pages)[4] == (5, "fact number 5 is here")


def test_chapter_headers_are_removed_even_once():
    pages = [(1, "text one\n92  |  ACTION POTENTIALS"), (2, "text two\nGLIA  |  93")]
    assert read_pdf.remove_headers(pages) == [(1, "text one"), (2, "text two")]


def test_two_line_footers_are_removed():
    pages = [
        (1, "text one\n22  |  1.3: UNDERSTAND BRAIN AND\nBEHAVIOR"),
        (2, "text two\n1.3: UNDERSTAND BRAIN AND\nBEHAVIOR  |  23"),
    ]
    assert read_pdf.remove_headers(pages) == [(1, "text one"), (2, "text two")]


def test_missing_video_notes_are_removed():
    note = (
        "One or more interactive elements has been excluded from this version of the text. "
        "You \ncan view them online here: https://example.edu/\nbook/?p=79#video-79-7 \nNext"
    )
    assert read_pdf.tidy("Before. " + note) == "Before. Next"


def test_words_split_across_lines_are_joined():
    assert read_pdf.tidy("neuro-\ntransmitter\n release") == "neurotransmitter release"


def test_joined_letters_become_normal():
    assert read_pdf.tidy("neurons ﬁre") == "neurons fire"


def test_words_split_across_pages_are_joined():
    assert read_pdf.join_pages("the hippo-", "campus stores") == "the hippocampus stores"


def test_passages_cover_everything_and_know_their_page():
    pages = [(n, f"Page {n} says something. " * 60) for n in range(1, 6)]
    passages = read_pdf.split_passages(pages)
    assert all(len(p["text"]) <= read_pdf.PASSAGE_SIZE for p in passages)
    assert all(p["text"].endswith(".") for p in passages)
    assert [p["place"] for p in passages] == sorted(p["place"] for p in passages)
    for number in range(1, 6):
        assert any(f"Page {number} says" in p["text"] for p in passages)


def test_passages_overlap():
    first, second = read_pdf.split_passages([(1, "One small fact here. " * 100)])[:2]
    assert second["text"][:50] in first["text"]


def test_long_text_without_spaces_still_finishes():
    assert len(read_pdf.split_passages([(1, "x" * 5000)])) == 4


def test_fingerprint_changes_with_the_text():
    assert ingest.fingerprint("T", {"text": "a"}) != ingest.fingerprint("T", {"text": "b"})


def test_book_details_are_stored_once(tmp_path, monkeypatch):
    (tmp_path / "b.md").write_text("# B\n\n## One\n" + "Neurons talk to each other. " * 10)
    monkeypatch.setattr(ingest, "BOOKS", tmp_path)
    details = {"title": "B", "author": "A", "license": "L", "url": "https://x.edu/"}
    book = {"id": "my-book", "file": "b.md", **details}
    assert ingest.make_book_card(book) == {"_id": "my-book", **details}
    passages = ingest.make_passages(book)
    assert passages
    for passage in passages:
        assert passage["book_id"] == "my-book"
        assert set(passage) == {"_id", "book_id", "place", "text", "fingerprint"}


def test_book_list_is_complete():
    books = book_list.load()
    assert len({book["id"] for book in books}) == len(books)
    for book in books:
        assert {"id", "file", "title", "author", "license", "url"} <= set(book)


def test_unfilled_env_is_caught(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb+srv://USERNAME:PASSWORD@x.mongodb.net/")
    with pytest.raises(SystemExit, match=".env"):
        config.mongodb_uri()


CONTENTS = """<nav class="toc"><a href="https://x.edu/b/front-matter/hi/">Hi</a>
<a href="https://x.edu/b/chapter/one/">One</a>
<a href="https://x.edu/b/chapter/one/#part-2">Inside one</a>
<a href="https://x.edu/b/chapter/two/">Two</a></nav>"""

CHAPTER = """<nav>Menu</nav><main id="content"><section><header><h1>One</h1></header>
<p>Sodium (Na<sup>+</sup>) goes <strong>in</strong>.</p><ul><li>First</li><li>Second</li></ul>
<table><tr><td>mV</td><td>-70</td></tr></table><script>track()</script></section></main>"""


def test_contents_lists_each_chapter_once():
    assert read_website.find_chapters(CONTENTS) == [
        ("One", "https://x.edu/b/chapter/one/"),
        ("Two", "https://x.edu/b/chapter/two/"),
    ]


def test_chapter_keeps_only_the_words():
    text = read_website.chapter_text(CHAPTER)
    assert text == "Sodium (Na+) goes in.\nFirst\nSecond\nmV -70"


def test_saved_website_is_cut_into_passages(tmp_path):
    path = tmp_path / "book.md"
    long_text = "Neurons talk to each other. " * 100
    path.write_text(f"# Book\nAuthor\n\n## One\n{long_text}\n\n## Two\n{long_text}\n")
    passages = ingest.read_book(path)
    assert {p["place"] for p in passages} == {"One", "Two"}
    assert all(len(p["text"]) <= read_pdf.PASSAGE_SIZE for p in passages)


def test_website_is_saved_and_blocked_pages_are_skipped(tmp_path, monkeypatch):
    (tmp_path / "books").mkdir()
    pages = {
        "https://x.edu/robots.txt": "User-agent: *\nDisallow: /b/chapter/two/",
        "https://x.edu/b/": CONTENTS,
        "https://x.edu/b/chapter/one/": CHAPTER,
    }
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(read_website, "WAIT", 0)
    monkeypatch.setattr(read_website, "get", lambda session, url: pages[url])
    book = {"title": "B", "author": "A", "license": "L", "url": "https://x.edu/b/", "file": "b.md"}
    read_website.save_book(book)
    chapters = read_website.read_chapters(tmp_path / "books" / "b.md")
    assert [title for title, _ in chapters] == ["One"]
    assert "Sodium (Na+)" in chapters[0][1]
