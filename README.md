# Inbox Concierge

An intelligent email classification app that uses AI to automatically organize your Gmail inbox into smart buckets.

## Features

- **Google OAuth** - Securely connect your Gmail account
- **AI-Powered Classification** - Uses Claude to intelligently categorize emails
- **Smart Buckets** - Default categories (Important, Can Wait, Newsletter, Auto-archive) plus custom buckets
- **Auto-Classification** - New emails are automatically classified on refresh
- **Bucket Management** - Create, edit, enable/disable buckets to customize your workflow

## Prerequisites

Before running locally, you'll need:

1. **Docker & Docker Compose** - For running the database (and optionally the full stack)
2. **Node.js 18+** - For the frontend (if running outside Docker)
3. **Python 3.11+** - For the backend (if running outside Docker)
4. **Google Cloud Project** - For Gmail API access
5. **Anthropic API Key** - For AI classification

---

## Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/inbox-concierge.git
cd inbox-concierge
```

### 2. Set Up Google Cloud OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable the **Gmail API**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Gmail API" and enable it
4. Configure OAuth consent screen:
   - Go to "APIs & Services" > "OAuth consent screen"
   - Choose "External" user type
   - Fill in app name, user support email, and developer email
   - Add scopes: `gmail.readonly`
   - Add your email as a test user
5. Create OAuth credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Web application"
   - Add authorized redirect URI: `http://localhost:8000/auth/callback`
   - Save your **Client ID** and **Client Secret**

### 3. Get Anthropic API Key

1. Go to [Anthropic Console](https://console.anthropic.com/)
2. Create an account or sign in
3. Generate an API key
4. Save your **API Key**

### 4. Configure Environment Variables

```bash
# Copy the example env file
cp backend/.env.example backend/.env

# Edit backend/.env with your values:
```

```env
# Database (keep as-is for Docker)
DATABASE_URL=postgresql://postgres:postgres@localhost:5434/inbox_concierge

# Google OAuth (from step 2)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback

# Anthropic (from step 3)
ANTHROPIC_API_KEY=your-anthropic-api-key

# Security (generate a random string)
SESSION_SECRET=generate-a-random-secret-here

# URLs
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000
```

To generate a random session secret:
```bash
openssl rand -hex 32
```

---

## Running Locally

### Option A: Docker Compose (Recommended)

This runs everything in containers:

```bash
# Start all services
docker-compose up --build

# The app will be available at:
# - Frontend: http://localhost:5173
# - Backend:  http://localhost:8000
```

### Option B: Manual Setup (Development)

Better for active development with hot-reload:

**Terminal 1 - Database:**
```bash
docker-compose up postgres
```

**Terminal 2 - Backend:**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

**Terminal 3 - Frontend:**
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The app will be available at:
- Frontend: http://localhost:5173
- Backend: http://localhost:8000

---

## Usage

1. Open http://localhost:5173
2. Click "Sign in with Google"
3. Authorize Gmail access (read-only)
4. Wait for initial email fetch and classification
5. Browse emails by bucket using the tabs
6. Click "Manage Buckets" to customize categories
7. Use "Refresh from Gmail" to fetch new emails

---

## Project Structure

```
inbox-concierge/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app entry point
│   │   ├── config.py         # Environment configuration
│   │   ├── database.py       # Database connection
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── routers/          # API endpoints
│   │   │   ├── auth.py       # Google OAuth routes
│   │   │   ├── emails.py     # Email & classification routes
│   │   │   └── buckets.py    # Bucket management routes
│   │   ├── services/         # Business logic
│   │   │   ├── auth.py       # OAuth token handling
│   │   │   ├── gmail.py      # Gmail API integration
│   │   │   ├── classifier.py # Classification orchestration
│   │   │   └── session.py    # Session management
│   │   └── llm/              # LLM abstraction
│   │       ├── base.py       # Provider interface
│   │       └── anthropic_provider.py
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── hooks/            # Custom hooks
│   │   ├── services/         # API client
│   │   └── App.tsx
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/auth/google` | Initiate OAuth flow |
| GET | `/auth/callback` | OAuth callback |
| POST | `/auth/logout` | Clear session |
| GET | `/auth/me` | Get current user |
| GET | `/emails` | Get emails (optional `?bucket_id=`) |
| POST | `/emails/refresh` | Fetch new emails & classify |
| POST | `/emails/classify` | Re-classify all emails |
| GET | `/buckets` | List buckets |
| POST | `/buckets` | Create bucket |
| PUT | `/buckets/{id}` | Update bucket |
| DELETE | `/buckets/{id}` | Delete bucket |
| POST | `/buckets/{id}/toggle` | Toggle bucket enabled |

---

## Tech Stack

- **Frontend**: React, TypeScript, Vite, Tailwind CSS
- **Backend**: Python, FastAPI, SQLAlchemy
- **Database**: PostgreSQL
- **AI**: Anthropic Claude (Sonnet 4.5)
- **Auth**: Google OAuth 2.0

---

## Troubleshooting

### "Invalid redirect URI"
Make sure your Google OAuth credentials have `http://localhost:8000/auth/callback` as an authorized redirect URI.

### "Gmail API not enabled"
Enable the Gmail API in your Google Cloud Console project.

### "Rate limit exceeded"
The app uses batched requests to avoid Gmail rate limits. If you still hit limits, try again in a few minutes.

### Database connection errors
Make sure PostgreSQL is running:
```bash
docker-compose up postgres
```

---

## License

MIT
