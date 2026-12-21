from datetime import datetime, timezone


class MongoActivityLogger:
    def __init__(self, mongo_db):
        self._collection = mongo_db["activity_log"]

    def log_operation(self, operation: str, record_id: int, performed_by: str, details: dict) -> None:
        document = {
            "operation": operation,
            "record_id": record_id,
            "performed_by": performed_by,
            "timestamp": datetime.now(timezone.utc),
            "details": details,
        }
        self._collection.insert_one(document)

    def get_all_logs(self, limit: int = 20) -> list[dict]:
        return list(self._collection.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit))

    def find_by_record_id(self, record_id: int) -> list[dict]:
        return list(self._collection.find({"record_id": record_id}, {"_id": 0}))

    def find_by_date_range(self, start_dt: datetime, end_dt: datetime) -> list[dict]:
        query = {"timestamp": {"$gte": start_dt, "$lte": end_dt}}
        return list(self._collection.find(query, {"_id": 0}))

    def count_by_operation(self) -> list[dict]:
        pipeline = [
            {"$group": {"_id": "$operation", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        return list(self._collection.aggregate(pipeline))