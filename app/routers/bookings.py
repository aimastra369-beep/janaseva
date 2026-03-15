"""Bookings router"""
from fastapi import APIRouter, HTTPException
from app.models.database import get_session, Booking, BookingStatus
from sqlalchemy import select

router = APIRouter()


@router.post("/")
async def create_booking(data: dict):
    """Create a new booking."""
    async with get_session() as session:
        booking = Booking(
            client_id=data["client_id"],
            provider_id=data["provider_id"],
            service_id=data.get("service_id"),
            notes=data.get("notes"),
            total_price=data.get("total_price"),
        )
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return {"id": booking.id, "status": booking.status}


@router.get("/{booking_id}")
async def get_booking(booking_id: int):
    """Get booking details."""
    async with get_session() as session:
        result = await session.execute(select(Booking).where(Booking.id == booking_id))
        booking = result.scalar_one_or_none()
        if not booking:
            raise HTTPException(404, "Booking not found")
        return {
            "id": booking.id,
            "status": booking.status,
            "scheduled_at": str(booking.scheduled_at) if booking.scheduled_at else None,
            "notes": booking.notes,
            "total_price": booking.total_price,
            "created_at": str(booking.created_at),
        }


@router.patch("/{booking_id}/status")
async def update_booking_status(booking_id: int, data: dict):
    """Update booking status."""
    async with get_session() as session:
        result = await session.execute(select(Booking).where(Booking.id == booking_id))
        booking = result.scalar_one_or_none()
        if not booking:
            raise HTTPException(404, "Booking not found")
        booking.status = BookingStatus(data["status"])
        await session.commit()
        return {"id": booking.id, "status": booking.status}
