from functools import lru_cache
import logging

import joblib

from ..config import settings

logger = logging.getLogger(__name__)


@lru_cache
def model():
    path = settings().model_path
    if not path.is_file():
        logger.warning("Model artifact missing. Running in rules-only mode.")
        return None
    return joblib.load(path)


def probability(text):
    estimator = model()
    if estimator is None:
        return None
    return float(estimator.predict_proba([text])[0, list(estimator.classes_).index(1)])
