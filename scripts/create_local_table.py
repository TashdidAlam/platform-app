import os

import boto3
from botocore.config import Config

client = boto3.client(
    "dynamodb",
    region_name=os.environ["AWS_REGION"],
    config=Config(retries={"mode": "standard", "total_max_attempts": 8}),
)
table = os.environ["ORDERS_TABLE"]

try:
    client.create_table(
        TableName=table,
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    print(f"Created {table}")
except client.exceptions.ResourceInUseException:
    print(f"{table} already exists")
