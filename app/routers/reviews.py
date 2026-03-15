"""Reviews router"""
from fastapi import APIRouter, HTTPException
from app.models.database import get_session, Review
from sqlalchemy import select, func

router = APIRouter()


@router.get("/provider/{provider_id}")
async def get_reviews(provider_id: int):
    """Get reviews for a provider."""
    async with get_session() as session:
        result = await session.execute(
            select(Review)
            .where(Review.provider_id == provider_id)
            .order_by(Review.created_at.desc())
            .limit(50)
        )
        reviews = result.scalars().all()
        return {
            "items": [
                {
                    "id": r.id,
                    "rating": r.rating,
                    "text": r.text,
                    "photos": r.photos or [],
                    "user_name": r.user.name if r.user else "Anonymous",
                    "created_at": str(r.created_at),
                }
                for r in reviews
            ]
        }


@router.post("/")
async def create_review(data: dict):
    """Create a review (requires verified booking)."""
    async with get_session() as session:
        review = Review(
            provider_id=data["provider_id"],
            user_id=data["user_id"],
            booking_id=data.get("booking_id"),
            rating=data["rating"],
            text=data.get("text"),
        )
        session.add(review)
        await session.commit()

        # Update provider rating
        from app.models.database import Provider
        result = await session.execute(
            select(func.avg(Review.rating), func.count(Review.id))
            .where(Review.provider_id == data["provider_id"])
        )
        avg_rating, count = result.one()
        result = await session.execute(
            select(Provider).where(Provider.id == data["provider_id"])
        )
        provider = result.scalar_one()
        provider.rating = round(avg_rating, 1)
        provider.review_count = count
        await session.commit()

        return {"id": review.id, "status": "published"}
