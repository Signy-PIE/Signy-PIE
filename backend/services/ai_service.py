"""LSF sign prediction. The browser extracts the MediaPipe landmarks, `ai_model` does the rest."""
import json
from dataclasses import dataclass

from ai_model.prediction import predire


@dataclass
class PredictionResult:
    word: str
    confidence: float


class VideoWordPredictor:
    def predict(self, payload: bytes) -> PredictionResult:
        """Predict the sign of a JSON capture: `points` (T, 96, 3), `valid` (T, 96) and `fps`."""
        try:
            capture = json.loads(payload)
            [best] = predire(capture["points"], capture["valid"], capture["fps"], top=1)
        except (KeyError, TypeError, OverflowError, RecursionError) as exc:
            raise ValueError("Enregistrement illisible") from exc
        return PredictionResult(word=best["signe"], confidence=best["score"])
