"""Auth routes — Google OAuth + JWT tokens"""
import os
import time
import httpx
from jose import jwt
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from authlib.integrations.httpx_client import AsyncOAuth2Client

router = APIRouter()

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URL = os.getenv("GOOGLE_REDIRECT_URL", "https://janasevanam.com/auth/google/callback")
JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
APP_URL = os.getenv("APP_URL", "https://janasevanam.com")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

SCOPES = "openid email profile"


def create_jwt(user_data: dict) -> str:
    """Create JWT token for authenticated user."""
    payload = {
        "sub": user_data["id"],
        "email": user_data["email"],
        "name": user_data["name"],
        "exp": datetime.utcnow() + timedelta(days=30),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


@router.get("/google")
async def google_login():
    """Redirect to Google OAuth consent screen."""
    from urllib.parse import urlencode
    params = urlencode({
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URL,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
    })
    return RedirectResponse(url=f"{GOOGLE_AUTH_URL}?{params}")


@router.get("/google/callback")
async def google_callback(request: Request):
    """Handle Google OAuth callback."""
    code = request.query_params.get("code")
    if not code:
        raise HTTPException(400, "Missing authorization code")

    # Exchange code for token
    client = AsyncOAuth2Client(
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        redirect_uri=GOOGLE_REDIRECT_URL,
    )
    try:
        token = await client.fetch_token(
            GOOGLE_TOKEN_URL,
            code=code,
        )
    except Exception as e:
        raise HTTPException(400, f"Token exchange failed: {e}")

    # Get user info
    async with httpx.AsyncClient() as http:
        resp = await http.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {token['access_token']}"}
        )
        profile = resp.json()

    # Create or update user in DB
    from app.models.database import get_session, User, UserRole
    async with get_session() as session:
        from sqlalchemy import select
        result = await session.execute(
            select(User).where(User.email == profile["email"])
        )
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                google_id=profile["id"],
                email=profile["email"],
                name=profile.get("name", ""),
                avatar_url=profile.get("picture"),
                role=UserRole.CLIENT,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

    # Create JWT
    jwt_token = create_jwt({
        "id": user.id,
        "email": user.email,
        "name": user.name,
    })

    # Redirect to frontend with token
    return RedirectResponse(
        url=f"{APP_URL}/auth/callback?token={jwt_token}&name={user.name}"
    )


@router.get("/me")
async def get_current_user(request: Request):
    """Get current user from JWT token."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(401, "Missing token")

    token = auth_header[7:]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return {
            "id": payload["sub"],
            "email": payload["email"],
            "name": payload["name"],
        }
    except Exception:
        raise HTTPException(401, "Invalid token")
