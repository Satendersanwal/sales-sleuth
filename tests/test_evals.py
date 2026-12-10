"""Check the checker: a scoring bug would make the accuracy figure meaningless."""
import pytest

from app.rag import DOCS_DIR
from evals.questions import QUESTIONS
from evals.run import evaluate
from evals.scoring import check, numbers_in


def test_reads_numbers_in_indian_and_western_formats():
    assert numbers_in("₹20,49,038 or 2,049,038") == [2049038, 2049038]
    assert numbers_in("about 20.5 lakh") == [2050000]
    assert numbers_in("336 orders in March") == [336]


def test_there_are_30_questions_pointing_at_real_documents():
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS) == 30
    assert all((DOCS_DIR / q["source"]).exists() for q in QUESTIONS if "source" in q)


def test_numbers_must_match():
    expect = {"number": 336, "tolerance": 0}
    assert check(expect, "There were 336 orders.")
    assert not check(expect, "There were 337 orders.")


def test_which_questions_need_the_right_option_first():
    expect = {"winner": "South", "options": ["North", "South"]}
    assert check(expect, "South led, ahead of North.")
    assert not check(expect, "North led, ahead of South.")


def test_why_questions_need_every_idea():
    expect = {"keywords": [["earbud"], ["stock", "customs"]]}
    assert check(expect, "Earbuds were out of stock.")
    assert not check(expect, "Earbuds were popular.")


def test_a_rate_limit_is_not_counted_as_a_wrong_answer():
    def limited(question):
        return [{"type": "error", "message": "The free Gemini limit has been reached."}]

    with pytest.raises(RuntimeError, match="limit"):
        evaluate(limited, QUESTIONS[0])
