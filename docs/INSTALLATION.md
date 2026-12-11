# LESS - Installation Guide

## Requirements

- Python 3.13
- Git
- Modern web browser
- Google Gemini API key (for AI features)

## 1. Clone the Repository

Clone the LESS repository from GitHub and open
the project directory.

## 2. Create a Virtual Environment

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

## 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

## 4. Environment Configuration

Create a local .env file containing:

- JWT_SECRET_KEY
- GEMINI_API_KEY
- GEMINI_MODEL

Never commit API keys or secret values to GitHub.

## 5. Database Setup

Database initialization and fictional demonstration
data setup are required before the first login.

## 6. Start the Application

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8002 --env-file .env
```

Open the application:

http://127.0.0.1:8002/app/

API documentation:

http://127.0.0.1:8002/docs

## 7. Testing

The project includes backend and browser-based tests
using Pytest and Playwright.

## Important

LESS is a portfolio demonstration.

Use fictional employee data only.

Production use requires additional security,
privacy and infrastructure reviews.
