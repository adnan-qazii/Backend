# Email OTP Authentication API (Production-Ready)

Enterprise-grade FastAPI backend with email OTP verification using AWS DynamoDB and Amazon SES. Features comprehensive security, logging, rate limiting, and error handling.

## 🚀 Features

- **Email OTP Verification**: Secure email-based authentication flow
- **JWT Authentication**: Stateless token-based authentication
- **Rate Limiting**: Protection against brute force attacks
- **Comprehensive Logging**: Structured logging with file and console output
- **Security Headers**: Production-ready security middleware
- **Error Handling**: Graceful error handling with detailed logging
- **Password Validation**: Configurable password strength requirements
- **OTP Attempt Tracking**: Prevents unlimited verification attempts
- **Single-Table DynamoDB**: Efficient data model with partition keys
- **Production-Ready**: Environment-based configuration and best practices

## 📁 Project Structure

```
backend/
├── app/
│   ├── core/
│   │   ├── config.py          # Application configuration
│   │   ├── security.py         # JWT & password utilities
│   │   └── logging.py          # Logging configuration
│   ├── db/
│   │   └── dynamo.py           # DynamoDB repositories
│   ├── middleware/
│   │   ├── rate_limit.py       # Rate limiting
│   │   └── security.py         # Security headers
│   ├── models/
│   │   └── user.py             # Pydantic models
│   ├── routers/
│   │   ├── auth.py             # Authentication endpoints
│   │   └── services.py         # Protected endpoints
│   ├── services/
│   │   ├── auth_service.py     # Auth business logic
│   │   ├── otp_service.py      # OTP generation
│   │   └── email_service.py    # Email sending
│   ├── utils/
│   │   └── deps.py             # FastAPI dependencies
│   └── main.py                 # Application entry point
├── logs/                       # Application logs
├── .env.example                # Environment template
├── requirements.txt            # Python dependencies
└── README.md
```

## 🔧 Setup & Installation

### Prerequisites

- Python 3.8+
- AWS Account with:
  - DynamoDB access
  - SES access (with verified sender email)
  - IAM credentials

### Installation Steps

1. **Clone and navigate to backend**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv env
   # Windows
   env\Scripts\activate
   # macOS/Linux
   source env/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Copy example file
   cp .env.example .env
   
   # Edit .env with your values
   # Generate JWT secret: python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

5. **Create DynamoDB table**
   ```bash
   python scripts/create_table.py
   ```
   
   Or manually via AWS CLI:
   ```bash
   aws dynamodb create-table \
     --table-name email_otp_app \
     --attribute-definitions \
       AttributeName=email,AttributeType=S \
       AttributeName=item_type,AttributeType=S \
     --key-schema \
       AttributeName=email,KeyType=HASH \
       AttributeName=item_type,KeyType=RANGE \
     --provisioned-throughput \
       ReadCapacityUnits=5,WriteCapacityUnits=5 \
     --region us-east-1
   ```

6. **Enable DynamoDB TTL** (optional but recommended)
   ```bash
   aws dynamodb update-time-to-live \
     --table-name email_otp_app \
     --time-to-live-specification \
       Enabled=true,AttributeName=expiry_time
   ```

7. **Verify SES email**
   ```bash
   # If in SES sandbox, verify sender email
   aws ses verify-email-identity --email-address noreply@yourdomain.com
   ```

## 🏃 Running the Application

### Development
```bash
uvicorn app.main:app --reload --port 8000
```

### Production
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`
- API Documentation: `http://localhost:8000/api/docs` (dev only)
- Health Check: `http://localhost:8000/health`

## 🗄️ Database Schema

### Single-Table Design (DynamoDB)

**Table**: `email_otp_app`

| Partition Key | Sort Key    | Attributes                                              |
|---------------|-------------|---------------------------------------------------------|
| email (S)     | item_type (S) | Varies by type                                          |

**USER Items** (item_type = "USER"):
```json
{
  "email": "user@example.com",
  "item_type": "USER",
  "password_hash": "bcrypt_hash",
  "is_verified": false,
  "created_at": "2024-01-01T00:00:00Z",
  "verified_at": "2024-01-01T00:10:00Z"  // Added on verification
}
```

**OTP Items** (item_type = "OTP"):
```json
{
  "email": "user@example.com",
  "item_type": "OTP",
  "otp": "123456",
  "expiry_time": 1704067200,  // Unix epoch, used for TTL
  "attempts": 0,
  "created_at": "2024-01-01T00:00:00Z"
}
```

## 📡 API Endpoints

aws dynamodb update-time-to-live \
  --table-name email_otp_app \
  --time-to-live-specification Enabled=true,AttributeName=expiry_time
```

### Create via Python script

You can also create the table and enable TTL using the included script:

```
cd backend
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt

# Ensure .env has AWS_REGION and DYNAMODB_TABLE set, plus credentials or an IAM role
python scripts/create_table.py
```

Notes:
- The script uses on-demand billing (`PAY_PER_REQUEST`). If you prefer provisioned throughput, use the CLI example above.
- Credentials are taken from environment or IAM role attached to the instance.

## Run Locally

Install dependencies and start server:

```
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API Flow

1. `POST /auth/register` with `{ email, password }` → creates user (if new) and sends OTP via SES
2. `POST /auth/verify` with `{ email, otp }` → verifies email, activates account
3. `POST /auth/login` with `{ email, password }` → returns JWT token
4. `GET /services/data` with `Authorization: Bearer <token>` → protected resource

## OTP Expiration
- OTP generated server-side, 6 digits, expires in 5 minutes.
- Stored with `expiry_time` epoch seconds.
- On verify, server checks `now > expiry_time`; expired OTP is deleted and user must request new OTP.
- If DynamoDB TTL is enabled, items auto-expire out-of-band.

## Deployment Notes (EC2)
- Store secrets in environment or SSM Parameter Store; never hardcode.
- Attach IAM role with DynamoDB + SES permissions or use access keys.
- Ensure security groups allow `:8000` if serving directly; or run behind Nginx.
- Verify `SES_SENDER_EMAIL` in your SES region; in Sandbox, also verify recipient emails.
- Configure CORS `FRONTEND_ORIGIN` to your deployed frontend domain.
