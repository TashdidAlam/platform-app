from datetime import UTC, datetime
from uuid import uuid4

import boto3
from pydantic import BaseModel, ConfigDict, Field

LIST_LIMIT = 100


class NewOrder(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    item: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=1000)


class Order(NewOrder):
    id: str
    created_at: str


class OrderStore:
    def __init__(self, table_name: str, region: str) -> None:
        self._table = boto3.resource("dynamodb", region_name=region).Table(table_name)

    def create(self, new_order: NewOrder) -> Order:
        order = Order(
            id=str(uuid4()),
            created_at=datetime.now(UTC).isoformat(),
            **new_order.model_dump(),
        )
        self._table.put_item(Item=order.model_dump())
        return order

    def get(self, order_id: str) -> Order | None:
        item = self._table.get_item(Key={"id": order_id}).get("Item")
        return Order.model_validate(item) if item else None

    def list(self) -> list[Order]:
        items = self._table.scan(Limit=LIST_LIMIT)["Items"]
        orders = [Order.model_validate(item) for item in items]
        return sorted(orders, key=lambda order: order.created_at, reverse=True)
