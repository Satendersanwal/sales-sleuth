"""Decide whether an answer is right with plain code, so no second model is needed."""
import re

_NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(lakhs?|crores?|million|thousand|k)\b)?", re.IGNORECASE)
_UNITS = {"lakh": 1e5, "crore": 1e7, "million": 1e6, "thousand": 1e3, "k": 1e3}


def numbers_in(text: str) -> list[float]:
    """Every number in the text, understanding both 2,049,038 and 20.49 lakh."""
    found = []
    for digits, unit in _NUMBER.findall(text):
        value = float(digits.replace(",", ""))
        if unit:
            value *= _UNITS[unit.lower().rstrip("s")]
        found.append(value)
    return found


def check(expect: dict, answer: str) -> bool:
    text = answer.lower()
    if "number" in expect:
        return any(abs(n - expect["number"]) <= expect["tolerance"] for n in numbers_in(answer))
    if "winner" in expect:
        # "Which ... the most?" The first option named has to be the right one.
        positions = {}
        for option in expect["options"]:
            match = re.search(rf"\b{re.escape(option.lower())}\b", text)
            if match:
                positions[option] = match.start()
        return bool(positions) and min(positions, key=positions.get) == expect["winner"]
    # Otherwise every group needs at least one of its phrases.
    return all(any(phrase in text for phrase in group) for group in expect["keywords"])
