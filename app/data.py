"""Sample sales data for a small online electronics store, January to June 2026.

The data is generated with a fixed random seed, so it is identical on every machine.
It contains a few deliberate events, each explained by a document in data/docs, so
that "why" questions have a real answer the agent has to dig out.
"""
import random
from datetime import date, datetime, timedelta

START = date(2026, 1, 1)
END = date(2026, 6, 30)

# name: (category, price in rupees, relative popularity)
PRODUCTS = {
    "Wireless Earbuds": ("Audio", 1999, 24),
    "Smart Watch": ("Wearables", 3499, 16),
    "Bluetooth Speaker": ("Audio", 1499, 14),
    "Phone Case": ("Accessories", 399, 22),
    "Power Bank": ("Accessories", 1299, 14),
    "Laptop Stand": ("Accessories", 899, 10),
}
REGIONS = ["North", "South", "East", "West"]


def _between(day: date, first: tuple[int, int], last: tuple[int, int]) -> bool:
    return date(2026, *first) <= day <= date(2026, *last)


def generate_orders(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    orders = []
    day = START
    while day <= END:
        sale = _between(day, (5, 10), (5, 17))
        count = rng.randint(27, 37)
        if day.weekday() >= 5:
            count = round(count * 1.2)
        if sale:
            count = round(count * 1.9)

        for _ in range(count):
            names = list(PRODUCTS)
            weights = [PRODUCTS[n][2] for n in names]
            if day >= date(2026, 6, 1):  # Smart Watch price rise cuts demand
                weights[names.index("Smart Watch")] = 7
            product = rng.choices(names, weights)[0]
            # Out of stock: the order is simply never placed.
            if product == "Wireless Earbuds" and _between(day, (4, 6), (4, 19)):
                continue

            category, price, _ = PRODUCTS[product]
            if product == "Smart Watch" and day >= date(2026, 6, 1):
                price = 4299
            if sale:
                price = round(price * 0.85)

            region = rng.choice(REGIONS)
            payment = rng.choices(["upi", "card", "cod"], [55, 30, 15])[0]
            quantity = rng.choices([1, 2, 3], [80, 15, 5])[0]

            roll = rng.random()
            status = "failed" if roll < 0.03 else "refunded" if roll < 0.07 else "completed"
            if _between(day, (3, 12), (3, 15)) and payment != "cod" and rng.random() < 0.85:
                status = "failed"  # payment gateway outage
            elif region == "North" and _between(day, (2, 9), (2, 22)) and rng.random() < 0.28:
                status = "refunded"  # warehouse delays

            orders.append(
                {
                    "order_id": f"ORD{len(orders) + 1:05d}",
                    "date": datetime.combine(day, datetime.min.time())
                    + timedelta(seconds=rng.randrange(86400)),
                    "product": product,
                    "category": category,
                    "region": region,
                    "channel": rng.choices(["app", "web"], [60, 40])[0],
                    "payment_method": payment,
                    "quantity": quantity,
                    "unit_price": price,
                    "amount": price * quantity,
                    "status": status,
                }
            )
        day += timedelta(days=1)
    return orders
