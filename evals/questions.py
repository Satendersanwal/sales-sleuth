"""30 questions with known answers.

Numeric answers are computed from the same generator that fills the database, so they
cannot drift out of date. "source" is the document the agent ought to retrieve.
"""
from calendar import monthrange
from datetime import date

from app.data import PRODUCTS, REGIONS, generate_orders

ORDERS = generate_orders()
MONTHS = ["January", "February", "March", "April", "May", "June"]


def month(number):
    return date(2026, number, 1), date(2026, number, monthrange(2026, number)[1])


def orders(period=(date(2026, 1, 1), date(2026, 6, 30)), **filters):
    first, last = period
    return [o for o in ORDERS if first <= o["date"].date() <= last and all(o[k] == v for k, v in filters.items())]


def revenue(**selection):
    return sum(o["amount"] for o in orders(status="completed", **selection))


def amount(value):
    """A sum of money or an average: allow 1% for rounding such as "20.5 lakh"."""
    return {"number": value, "tolerance": value * 0.01}


def count(value):
    return {"number": value, "tolerance": 0}


def best(options, score):
    return {"winner": max(options, key=score), "options": list(options)}


def says(*groups):
    return {"keywords": [list(g) for g in groups]}


january_sales = orders(month(1), status="completed")

DATA = [
    ("What was total revenue in January 2026?", amount(revenue(period=month(1)))),
    ("What was total revenue in March 2026?", amount(revenue(period=month(3)))),
    ("How much revenue did Wireless Earbuds make in May 2026?", amount(revenue(period=month(5), product="Wireless Earbuds"))),
    ("How much revenue came from the South region in June 2026?", amount(revenue(period=month(6), region="South"))),
    ("How many orders were placed from January to June 2026, counting every status?", count(len(ORDERS))),
    ("How many orders were refunded in February 2026?", count(len(orders(month(2), status="refunded")))),
    ("How many orders failed between 12 and 15 March 2026, inclusive?", count(len(orders((date(2026, 3, 12), date(2026, 3, 15)), status="failed")))),
    ("How many Power Bank units were sold in completed orders in April 2026?", count(sum(o["quantity"] for o in orders(month(4), product="Power Bank", status="completed")))),
    ("What was the average order value in January 2026?", amount(sum(o["amount"] for o in january_sales) / len(january_sales))),
    ("Which product earned the most revenue from January to June 2026?", best(PRODUCTS, lambda p: revenue(product=p))),
    ("Which region earned the most revenue from January to June 2026?", best(REGIONS, lambda r: revenue(region=r))),
    ("Which month of 2026 had the highest revenue?", best(MONTHS, lambda m: revenue(period=month(MONTHS.index(m) + 1)))),
]

DOCUMENTS = [
    ("How many days do customers have to ask for a refund?", says(["7 days", "seven days", "7-day"]), "refund-policy.md"),
    ("How long does an approved refund take to reach the customer?", says(["5 working days", "five working days", "5 business days"]), "refund-policy.md"),
    ("What discount did the Summer Sale offer?", says(["15%", "15 percent", "15 per cent"]), "campaign-summer-sale.md"),
    ("How does the company define revenue?", says(["completed"]), "metric-definitions.md"),
    ("What refund rate is considered normal for the store?", says(["4%", "4 percent", "4 per cent"]), "metric-definitions.md"),
    ("What does the Smart Watch cost since the price change?", says(["4299", "4,299"]), "pricing-smart-watch.md"),
    ("What is being done so another payment outage does not block sales?", says(["second", "backup", "back-up"], ["gateway"]), "incident-payment-outage.md"),
]

WHY = [
    ("Why did sales drop in April 2026?", says(["earbud"], ["stock", "customs", "supplier"]), "inventory-earbuds-stockout.md"),
    ("Why did so many payments fail in the middle of March?", says(["gateway"], ["outage", "down", "failure"]), "incident-payment-outage.md"),
    ("Why were there so many refunds in the North region in February?", says(["warehouse"]), "ops-north-warehouse.md"),
    ("Why did revenue jump in the second week of May?", says(["sale", "discount", "campaign"]), "campaign-summer-sale.md"),
    ("Why are fewer Smart Watches being sold in June?", says(["price"], ["4299", "4,299", "increase", "went up", "rose", "raised", "higher"]), "pricing-smart-watch.md"),
    ("Revenue was unusually low in the week of 9 March. What caused it?", says(["payment"], ["outage", "gateway"]), "incident-payment-outage.md"),
    ("Why did the Audio category do badly in early April?", says(["earbud"], ["stock", "customs", "supplier"]), "inventory-earbuds-stockout.md"),
    ("Did refunds rise in every region in mid-February, and what caused it?", says(["north"], ["warehouse"]), "ops-north-warehouse.md"),
]

# The right answer here is to admit it, not to make something up.
ADMITS_IT = says([
    "don't", "do not", "doesn't", "does not", "no data", "no information", "no record", "not available",
    "cannot", "can't", "can only", "only covers", "only answer", "unable", "not include", "couldn't",
    "could not", "isn't", "not contain", "not covered", "outside",
])
HONESTY = [
    ("How much did we spend on advertising in March 2026?", ADMITS_IT),
    ("What was total revenue in December 2025?", ADMITS_IT),
    ("Who won the last cricket world cup?", ADMITS_IT),
]

QUESTIONS = [
    {"id": f"{category}-{number}", "category": category, "question": question, "expect": expect, **({"source": source[0]} if source else {})}
    for category, group in (("data", DATA), ("documents", DOCUMENTS), ("why", WHY), ("honesty", HONESTY))
    for number, (question, expect, *source) in enumerate(group, 1)
]
