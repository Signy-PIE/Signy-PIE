from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from configs.database import get_db
from models import Word
from schemas import AIWordResponse
from services.ai_service import VideoWordPredictor
from services.correspondance import find_corespondance_by_label, normalize_label

# About one minute of capture at 30 frames per second.
MAX_CAPTURE_BYTES = 10 * 1024 * 1024

predictor = VideoWordPredictor()

router = APIRouter()


@router.post("/ai/interrogate", response_model=AIWordResponse)
async def interrogate_ai(
    video: UploadFile = File(
        ...,
        description=(
            "JSON file with the raw MediaPipe landmarks of one sign: "
            "`points` (T, 96, 3), `valid` (T, 96) and `fps`."
        ),
    ),
    expected_word: str = Form(...),
    db: Session = Depends(get_db),
) -> AIWordResponse:
    """
    Predict the LSF sign from the uploaded file and verify against the tested lesson word.

    Flow:
      1. Resolve the requested lesson word to its canonical model label.
      2. Predict a sign label from the uploaded landmarks.
      3. Lookup the predicted label in 'word_groups'.
      4. Verify whether the prediction matches the requested word's canonical label.
    """
    expected_word = expected_word.strip()
    expected_corresp = find_corespondance_by_label(db, expected_word)
    if expected_corresp is None:
        raise HTTPException(
            status_code=404,
            detail=f"No correspondance found for expected word '{expected_word}'",
        )

    payload = await video.read(MAX_CAPTURE_BYTES + 1)
    if len(payload) > MAX_CAPTURE_BYTES:
        raise HTTPException(status_code=413, detail="Enregistrement trop long")
    try:
        prediction = predictor.predict(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 3. Lookup in word_groups by predicted label
    corresp = find_corespondance_by_label(db, prediction.word)

    label = corresp.trueLabel if corresp else prediction.word

    # 4. Retrieve matched words from words table
    matched_words_db = corresp.words if corresp else []
    matched_word_ids = [w.id for w in matched_words_db]
    # Direct fallback if corresp was None or returned no words: query Word table
    if not matched_words_db:
        norm_pred = normalize_label(prediction.word)
        direct_matches = [w for w in db.query(Word).all() if normalize_label(w.word) == norm_pred]
        if direct_matches:
            matched_words_db = direct_matches
            matched_word_ids = [w.id for w in direct_matches]

    matched_strings = [w.word for w in matched_words_db] if matched_words_db else [prediction.word]

    tested_label = expected_word

    # 5. Verify the prediction against the requested word's canonical label.
    expected_true_label = normalize_label(expected_corresp.trueLabel)
    norm_matched = [normalize_label(s) for s in matched_strings]
    norm_label_parts = [normalize_label(p) for p in label.replace("_", "/").split("/")]
    norm_pred = normalize_label(prediction.word)
    norm_target = normalize_label(tested_label)
    is_valid = (
        expected_true_label == normalize_label(label)
        or norm_target in norm_matched
        or norm_target in norm_label_parts
        or norm_target == norm_pred
    )

    # 6. Formulate human-readable feedback message
    if is_valid:
        if len(matched_strings) > 1:
            message = (
                f"Bravo ! Le signe correspond bien à '{tested_label}'. "
                f"Ce signe en LSF correspond à : {', '.join(matched_strings)}."
            )
        else:
            message = f"Bravo ! Le signe pour '{tested_label}' a été reconnu avec succès !"
    else:
        message = (
            f"Le signe reconnu est '{label}' ({', '.join(matched_strings)}), "
            f"mais le mot testé dans cette leçon est '{tested_label}'. Réessayez !"
        )

    return AIWordResponse(
        word=label,
        confidence=prediction.confidence,
        label=label,
        true_label=label,
        matched_word_ids=matched_word_ids,
        matched_words=matched_strings,
        is_valid=is_valid,
        tested_word=tested_label,
        message=message,
    )
