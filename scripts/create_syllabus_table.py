"""
Script to create the Syllabus DynamoDB table.
"""
import boto3
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_syllabus_table():
    """
    Create Syllabus table in DynamoDB.
    
    Table Structure:
    - Primary Key: id (String) - UUID
    - GSI: subject-index (subject as partition key)
    - Attributes: subject, chapter, section, title, weightage, order_no
    """
    dynamodb = boto3.resource(
        'dynamodb',
        region_name=os.getenv('AWS_REGION', 'us-east-1'),
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
    )
    
    table_name = os.getenv('DYNAMODB_SYLLABUS_TABLE', 'email_otp_app_syllabus')
    
    try:
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'id',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'id',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'subject',
                    'AttributeType': 'S'
                },
                {
                    'AttributeName': 'order_no',
                    'AttributeType': 'N'
                }
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'subject-index',
                    'KeySchema': [
                        {
                            'AttributeName': 'subject',
                            'KeyType': 'HASH'
                        },
                        {
                            'AttributeName': 'order_no',
                            'KeyType': 'RANGE'
                        }
                    ],
                    'Projection': {
                        'ProjectionType': 'ALL'
                    },
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        
        # Wait until the table exists
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        
        print(f"✓ Table '{table_name}' created successfully!")
        print(f"  Table status: {table.table_status}")
        
    except dynamodb.meta.client.exceptions.ResourceInUseException:
        print(f"✓ Table '{table_name}' already exists")
    except Exception as e:
        print(f"✗ Error creating table: {e}")
        raise

if __name__ == '__main__':
    create_syllabus_table()
