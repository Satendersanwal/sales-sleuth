from pymongo import ASCENDING, MongoClient
from pymongo.errors import BulkWriteError

from . import config
from .data import generate_orders


def connect(uri: str):
    client = MongoClient(uri, serverSelectionTimeoutMS=8000)
    return client[config.DB_NAME]


def seed_orders(db) -> int:
    """Load the sample orders. Safe to call repeatedly: only missing orders are added."""
    orders = generate_orders()
    if db.orders.count_documents({}) >= len(orders):
        return 0
    db.orders.create_index([("order_id", ASCENDING)], unique=True)
    db.orders.create_index([("date", ASCENDING)])
    existing = {o["order_id"] for o in db.orders.find({}, {"order_id": 1})}
    missing = [o for o in orders if o["order_id"] not in existing]
    try:
        db.orders.insert_many(missing, ordered=False)
    except BulkWriteError:
        pass  # another request inserted some of them at the same moment
    return len(missing)
