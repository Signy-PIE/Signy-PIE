from models import Word
from services.seed import sync_words
from services.words_data import WORDS


def test_every_dictionary_word_redirects_to_its_video(client):
    words = {word["string"]: word for word in client.get("/words").json()}

    for entry in WORDS:
        path = words[entry["label"]]["video"]
        # The frontend prefixes this value with the API base URL.
        assert path.startswith("/")
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == entry["video_url"]


def test_unknown_video_file_returns_404(client):
    assert client.get("/videos/9999.mp4").status_code == 404


def test_sync_words_keeps_ids_and_adds_no_duplicate(db):
    before = {word.id: word.word for word in db.query(Word).all()}
    sync_words(db)

    assert {word.id: word.word for word in db.query(Word).all()} == before
    assert set(before.values()) == {entry["label"] for entry in WORDS}
