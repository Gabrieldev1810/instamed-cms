# InstaMed CMS API Server

FastAPI backend for managing InstaMed CAI chat data and analytics.

## Setup

1. Create virtual environment:
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
copy .env.example .env
# Edit .env with your database credentials
```

4. Run the server:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

- `GET /api/health` - Health check
- `GET /api/conversations` - List conversations with pagination
- `GET /api/conversations/{id}` - Get single conversation
- `GET /api/analytics/overview` - Dashboard analytics
- `POST /api/auth/login` - User authentication

## Development

- API documentation: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## Default Login

- Username: `admin`
- Password: `secret`