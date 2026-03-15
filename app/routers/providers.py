"""Providers router"""
from fastapi import APIRouter, HTTPException, Query
from app.models.database import get_session, Provider, User
from sqlalchemy import select

router = APIRouter()


@router.get("/")
async def list_providers(
    category: int | None = None,
    city: str | None = None,
    q: str | None = None,
    min_rating: float = 0,
    page: int = 1,
    limit: int = 20,
):
    """Search and list service providers."""
    async with get_session() as session:
        query = select(Provider).where(Provider.is_available == True)

        if category:
            query = query.where(Provider.category_id == category)
        if city:
            query = query.where(Provider.city.ilike(f"%{city}%"))
        if min_rating:
            query = query.where(Provider.rating >= min_rating)

        query = query.offset((page - 1) * limit).limit(limit)
        result = await session.execute(query)
        providers = result.scalars().all()

        return {
            "total": len(providers),
            "page": page,
            "items": [
                {
                    "id": p.id,
                    "name": p.display_name,
                    "city": p.city,
                    "category_id": p.category_id,
                    "rating": p.rating,
                    "review_count": p.review_count,
                    "hourly_rate": p.hourly_rate,
                    "currency": p.currency,
                    "is_verified": p.is_verified,
                    "photos": p.photos or [],
                }
                for p in providers
            ],
        }


@router.get("/{provider_id}")
async def get_provider(provider_id: int):
    """Get provider details."""
    async with get_session() as session:
        result = await session.execute(
            select(Provider).where(Provider.id == provider_id)
        )
        provider = result.scalar_one_or_none()
        if not provider:
            raise HTTPException(404, "Provider not found")

        return {
            "id": provider.id,
            "name": provider.display_name,
            "bio": provider.bio,
            "city": provider.city,
            "address": provider.address,
            "rating": provider.rating,
            "review_count": provider.review_count,
            "hourly_rate": provider.hourly_rate,
            "currency": provider.currency,
            "is_verified": provider.is_verified,
            "is_available": provider.is_available,
            "photos": provider.photos or [],
            "certifications": provider.certifications or [],
            "working_hours": provider.working_hours or {},
        }
