"""The planted events must be clearly visible, or the "why" questions have no answer."""
from datetime import date

from app.data import generate_orders

ORDERS = generate_orders()


def between(first, last):
    return [o for o in ORDERS if date(2026, *first) <= o["date"].date() <= date(2026, *last)]


def share(orders, status):
    return sum(o["status"] == status for o in orders) / len(orders)


def test_data_is_reproducible():
    assert generate_orders() == ORDERS


def test_payment_outage_raises_failures():
    assert share(between((3, 12), (3, 15)), "failed") > 0.5
    assert share(between((3, 20), (3, 31)), "failed") < 0.1


def test_earbuds_are_never_sold_during_the_stockout():
    assert not [o for o in between((4, 6), (4, 19)) if o["product"] == "Wireless Earbuds"]


def test_summer_sale_lifts_daily_orders():
    assert len(between((5, 10), (5, 17))) / 8 > 1.5 * len(between((5, 20), (5, 31))) / 12


def test_north_refunds_spike_during_the_warehouse_move():
    window = between((2, 9), (2, 22))
    north = [o for o in window if o["region"] == "North"]
    others = [o for o in window if o["region"] != "North"]
    assert share(north, "refunded") > 3 * share(others, "refunded")
