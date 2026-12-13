import json
from pathlib import Path

import pytest

from routes import ai
from services.ai_service import PredictionResult

CAPTURE = json.loads((Path(__file__).parent / "exemple_capture.json").read_text())  # Sign: bonjour


def interrogate(client, capture, expected_word="Bonjour"):
    payload = capture if isinstance(capture, bytes) else json.dumps(capture).encode()
    return client.post(
        "/ai/interrogate",
        data={"expected_word": expected_word},
        files={"video": ("capture.json", payload)},
    )


@pytest.mark.parametrize(("expected_word", "is_valid"), [("Bonjour", True), ("Merci", True), ("Non", False)])
def test_reference_capture(client, expected_word, is_valid):
    data = interrogate(client, CAPTURE, expected_word).json()

    assert data["label"] == "bonjour/merci"
    assert data["is_valid"] is is_valid


@pytest.mark.parametrize(("expected_word", "prediction"), [("Non", "non"), ("Au revoir", "au-revoir")])
def test_singleton_words_are_validated_without_groups(client, monkeypatch, expected_word, prediction):
    monkeypatch.setattr(
        ai.predictor,
        "predict",
        lambda _: PredictionResult(prediction, 0.9),
    )

    response = interrogate(client, b"", expected_word)
    data = response.json()

    assert response.status_code == 200
    assert data["is_valid"] is True
    assert data["matched_words"] == [expected_word]
    assert len(data["matched_word_ids"]) == 1


@pytest.mark.parametrize("capture", [
    b"",
    b"\x93NUMPY",
    b"[]",
    {"points": CAPTURE["points"], "valid": CAPTURE["valid"]},
    {**CAPTURE, "fps": "30"},
    {**CAPTURE, "fps": 0},
    {**CAPTURE, "points": CAPTURE["points"][:4], "valid": CAPTURE["valid"][:4]},
    {**CAPTURE, "valid": [[False] * 96] * len(CAPTURE["points"])},
])
def test_unusable_capture_is_rejected(client, capture):
    assert interrogate(client, capture).status_code == 400


def test_oversized_capture_is_rejected(client, monkeypatch):
    monkeypatch.setattr(ai, "MAX_CAPTURE_BYTES", 100)
    assert interrogate(client, CAPTURE).status_code == 413


def test_lesson_words_accept_only_their_own_sign(client, monkeypatch):
    signs = {
        "Âge": {"age"}, "Bonjour": {"bonjour", "merci"}, "Merci": {"bonjour", "merci"},
        "Habiter": {"habiter"}, "Non": {"non"}, "Prénom": {"prenom"},
    }
    # Singleton model labels are resolved directly to dictionary words.
    labels = set().union(*signs.values(), {"au-revoir"})
    for word, expected in signs.items():
        accepted = set()
        for label in labels:
            monkeypatch.setattr(ai.predictor, "predict", lambda _, label=label: PredictionResult(label, 0.9))
            if interrogate(client, b"", word).json()["is_valid"]:
                accepted.add(label)
        assert accepted == expected, word
