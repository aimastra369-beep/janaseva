"""Services router"""
from fastapi import APIRouter, HTTPException
from app.models.database import get_session, Service
from sqlalchemy import select

router = APIRouter()


@router.get("/")
async def list_services(provider_id: int | None = None):
    """List services, optionally filtered by provider."""
    async with get_session() as session:
        query = select(Service).where(Service.is_active == True)
        if provider_id:
            query = query.where(Service.provider_id == provider_id)
        result = await session.execute(query)
        services = result.scalars().all()

        return {
            "items": [
                {
                    "id": s.id,
                    "provider_id": s.provider_id,
                    "name": s.name,
                    "description": s.description,
                    "price": s.price,
                    "duration_minutes": s.duration_minutes,
                }
                for s in services
            ]
        }
