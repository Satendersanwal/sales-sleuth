"""Run model-written MongoDB queries, allowing only read-only operations.

The model's output is untrusted input: a user could ask it to delete data. Only the
stages listed here are accepted, so anything that writes, reads other collections,
or runs JavaScript is rejected before it reaches the database.
"""
from bson import json_util

ALLOWED_STAGES = {
    "$match", "$group", "$sort", "$limit", "$skip", "$project", "$addFields", "$set",
    "$count", "$unwind", "$sortByCount", "$bucket", "$bucketAuto", "$facet", "$replaceRoot",
}
BANNED_OPERATORS = {"$where", "$function", "$accumulator"}
MAX_ROWS = 50
TIMEOUT_MS = 5000


class UnsafeQuery(ValueError):
    pass


def _reject_banned_operators(value) -> None:
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in BANNED_OPERATORS:
                raise UnsafeQuery(f"Operator {key} is not allowed.")
            _reject_banned_operators(inner)
    elif isinstance(value, list):
        for inner in value:
            _reject_banned_operators(inner)


def _check_stages(pipeline) -> None:
    if not isinstance(pipeline, list) or not pipeline:
        raise UnsafeQuery("The pipeline must be a non-empty JSON array of stages.")
    for stage in pipeline:
        if not isinstance(stage, dict) or len(stage) != 1:
            raise UnsafeQuery("Each stage must be an object with exactly one key.")
        name, body = next(iter(stage.items()))
        if name not in ALLOWED_STAGES:
            raise UnsafeQuery(f"Stage {name} is not allowed.")
        if name == "$facet":
            if not isinstance(body, dict):
                raise UnsafeQuery("$facet must be an object.")
            for sub_pipeline in body.values():
                _check_stages(sub_pipeline)


def parse_pipeline(text: str) -> list[dict]:
    try:
        pipeline = json_util.loads(text)
    except Exception as error:
        raise UnsafeQuery(f"Not valid JSON: {error}") from error
    _check_stages(pipeline)
    _reject_banned_operators(pipeline)
    return pipeline


def run_pipeline(db, text: str) -> list[dict]:
    pipeline = [*parse_pipeline(text), {"$limit": MAX_ROWS}]
    return list(db.orders.aggregate(pipeline, maxTimeMS=TIMEOUT_MS))
