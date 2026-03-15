# JanaSeva Backend

## Quick Start

```bash
cd janasevanam

# Set up environment
cp .env.example .env
# Edit .env with your Google OAuth credentials + JWT secret

# Start services
docker compose up -d

# API runs at http://localhost:8000
```

## API Endpoints

- `GET /api/categories` — List service categories
- `GET /api/providers?category=1&city=Kochi` — Search providers
- `GET /api/providers/{id}` — Provider details
- `GET /api/services?provider_id=1` — List services
- `POST /api/bookings` — Create booking
- `GET /api/reviews/provider/{id}` — Provider reviews
- `GET /api/auth/google` — Google OAuth login

## Google OAuth Setup

1. console.cloud.google.com → APIs → Credentials
2. Create OAuth 2.0 Client (Web application)
3. Redirect URI: `https://janasevanam.com/auth/google/callback`
4. Copy Client ID + Secret to `.env`

## Frontend

Open `index.html` in browser. Login button triggers Google OAuth → API creates user → JWT token stored in browser.
