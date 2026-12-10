"""Weekly revenue for the chart on the home page."""
from datetime import datetime, timedelta

FIRST_MONDAY = datetime(2026, 1, 5)
WEEKS = 25  # full weeks only: a half week at either end would look like a sales drop


def weekly_revenue(db) -> list[dict]:
    end = FIRST_MONDAY + timedelta(weeks=WEEKS)
    days = db.orders.aggregate(
        [
            {"$match": {"status": "completed", "date": {"$gte": FIRST_MONDAY, "$lt": end}}},
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$date"}}, "revenue": {"$sum": "$amount"}}},
        ]
    )
    totals = [0] * WEEKS
    for day in days:
        totals[(datetime.fromisoformat(day["_id"]) - FIRST_MONDAY).days // 7] += day["revenue"]
    return [
        {"week": (FIRST_MONDAY + timedelta(weeks=i)).date().isoformat(), "revenue": total}
        for i, total in enumerate(totals)
    ]
