import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from app.config import Settings
from app.main import create_app

TABLE = "orders-test"
REGION = "us-east-1"


@pytest.fixture
def make_client(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.delenv("AWS_PROFILE", raising=False)

    def build(chaos_enabled: bool = False) -> TestClient:
        settings = Settings(
            environment="test",
            commit="abc1234",
            region=REGION,
            orders_table=TABLE,
            chaos_enabled=chaos_enabled,
        )
        return TestClient(create_app(settings))

    with mock_aws():
        boto3.client("dynamodb", region_name=REGION).create_table(
            TableName=TABLE,
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield build


@pytest.fixture
def client(make_client):
    return make_client()
