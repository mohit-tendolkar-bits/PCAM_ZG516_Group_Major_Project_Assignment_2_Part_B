import json, logging
from pydantic import ValidationError

logger = logging.getLogger(__name__)

def parse_and_validate(text: str, model):
    try:
        data = json.loads(text)
        return model.model_validate(data), True, None
    except json.JSONDecodeError as exc:
        logger.warning("First-pass JSON parse failure: %s", exc)
        return None, False, str(exc)
    except ValidationError as exc:
        logger.warning("First-pass Pydantic validation failure: %s", exc)
        return None, False, str(exc)

def repair_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end >= start:
        return text[start:end+1]
    return text
