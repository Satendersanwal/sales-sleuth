import json

import pytest

from app.safe_query import MAX_ROWS, UnsafeQuery, parse_pipeline, run_pipeline


@pytest.mark.parametrize(
    "pipeline",
    [
        [{"$out": "stolen"}],
        [{"$merge": {"into": "orders"}}],
        [{"$lookup": {"from": "users", "as": "u", "localField": "a", "foreignField": "b"}}],
        [{"$match": {"$where": "sleep(1000)"}}],
        [{"$project": {"x": {"$function": {"body": "f", "args": [], "lang": "js"}}}}],
        [{"$facet": {"a": [{"$out": "stolen"}]}}],
        [{"$match": {}, "$out": "stolen"}],
        [],
    ],
)
def test_rejects_anything_that_is_not_read_only(pipeline):
    with pytest.raises(UnsafeQuery):
        parse_pipeline(json.dumps(pipeline))


def test_rejects_text_that_is_not_json():
    with pytest.raises(UnsafeQuery, match="Not valid JSON"):
        parse_pipeline("delete everything")


def test_understands_dates_and_returns_totals(db):
    rows = run_pipeline(
        db,
        json.dumps(
            [
                {"$match": {"date": {"$gte": {"$date": "2026-03-01T00:00:00Z"}, "$lt": {"$date": "2026-04-01T00:00:00Z"}}, "status": "completed"}},
                {"$group": {"_id": None, "revenue": {"$sum": "$amount"}}},
            ]
        ),
    )
    assert rows[0]["revenue"] > 0


def test_caps_the_number_of_rows(db):
    assert len(run_pipeline(db, '[{"$match": {}}]')) == MAX_ROWS
