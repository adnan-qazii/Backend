import os
import sys
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

# Ensure backend root is on sys.path so `app` package is importable
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.append(str(BACKEND_ROOT))

# Load app settings from .env (via Pydantic BaseSettings)
from app.core.config import settings


def ensure_table(table_name: str, region: str) -> None:
    """Create the single-table DynamoDB schema (email + item_type) and enable TTL.

    - Partition key: email (S)
    - Sort key: item_type (S) → values: USER, OTP
    - TTL on attribute: expiry_time (affects OTP items)
    - Billing: On-demand (PAY_PER_REQUEST) for simpler prod ops
    """
    kwargs = {"region_name": region}
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        if settings.AWS_SESSION_TOKEN:
            kwargs["aws_session_token"] = settings.AWS_SESSION_TOKEN
    # If no explicit creds provided, fall back to default provider chain (env vars, shared config, IAM role)
    dynamodb = boto3.client("dynamodb", **kwargs)

    try:
        dynamodb.create_table(
            TableName=table_name,
            AttributeDefinitions=[
                {"AttributeName": "email", "AttributeType": "S"},
                {"AttributeName": "item_type", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "email", "KeyType": "HASH"},
                {"AttributeName": "item_type", "KeyType": "RANGE"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Creating table '{table_name}' in region '{region}' ...")
    except dynamodb.exceptions.ResourceInUseException:
        print(f"Table '{table_name}' already exists.")

    # Wait until the table exists
    waiter = dynamodb.get_waiter("table_exists")
    waiter.wait(TableName=table_name)
    desc = dynamodb.describe_table(TableName=table_name)
    print(f"Table status: {desc['Table']['TableStatus']}")

    # Enable TTL on 'expiry_time'
    try:
        ttl_desc = dynamodb.describe_time_to_live(TableName=table_name)
        status = ttl_desc.get("TimeToLiveDescription", {}).get("TimeToLiveStatus")
        if status != "ENABLED":
            dynamodb.update_time_to_live(
                TableName=table_name,
                TimeToLiveSpecification={"Enabled": True, "AttributeName": "expiry_time"},
            )
            print("TTL enabled on attribute 'expiry_time'.")
        else:
            print("TTL already enabled.")
    except ClientError as e:
        print(f"TTL configuration error: {e}")


def main():
    # Allow overriding via env; fall back to app settings
    table_name = os.environ.get("DYNAMODB_TABLE", settings.DYNAMODB_TABLE)
    region = os.environ.get("AWS_REGION", settings.AWS_REGION)

    if not table_name or not region:
        raise RuntimeError("DYNAMODB_TABLE and AWS_REGION must be set via .env or environment variables.")

    ensure_table(table_name, region)


if __name__ == "__main__":
    main()
