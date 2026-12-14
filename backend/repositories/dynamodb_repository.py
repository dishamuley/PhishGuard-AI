import time

class DynamoDBRepository:
    """Owner partitions isolate authenticated users; timestamp-prefixed sort key orders recent records."""
    def __init__(self, table):
        self.table = table

    def health(self):
        # No additional IAM permission required; exercise the query path.
        self.recent("__health_check__", 1)

    def save(self, owner, record):
        self.table.put_item(Item={"owner": owner, "sort_key": record["timestamp"] + "#" + record["scan_id"], **record},
                            ConditionExpression="attribute_not_exists(sort_key)")

    def recent(self, owner, limit):
        items = []
        cursor = None
        # Bound pages, and exclude records not yet removed by asynchronous TTL.
        for _ in range(20):
            params = {"KeyConditionExpression": "#o = :owner", "ExpressionAttributeNames": {"#o": "owner"},
                      "ExpressionAttributeValues": {":owner": owner}, "ScanIndexForward": False,
                      "Limit": min(100, limit-len(items)), "ConsistentRead": True}
            if cursor:
                params["ExclusiveStartKey"] = cursor
            page = self.table.query(**params)
            for item in page.get("Items", []):
                if int(item["expires_at"]) > int(time.time()):
                    items.append({"scan_id": item["scan_id"], "category": item["category"],
                                  "risk_score": int(item["risk_score"]), "classification": item["classification"],
                                  "timestamp": item["timestamp"], "expires_at": int(item["expires_at"])})
            cursor = page.get("LastEvaluatedKey")
            if not cursor or len(items) >= limit:
                break
        return items[:limit]
