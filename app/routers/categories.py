"""Categories router"""
from fastapi import APIRouter
from app.models.database import get_session, Category
from sqlalchemy import select

router = APIRouter()


@router.get("/")
async def list_categories():
    """List all service categories."""
    async with get_session() as session:
        result = await session.execute(
            select(Category).where(Category.is_active == True).order_by(Category.sort_order)
        )
        categories = result.scalars().all()

        return {
            "items": [
                {
                    "id": c.id,
                    "name": c.name,
                    "name_ru": c.name_ru,
                    "name_ml": c.name_ml,
                    "icon": c.icon,
                    "color": c.color,
                }
                for c in categories
            ]
        }
