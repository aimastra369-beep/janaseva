"""Database setup and models"""
import os
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship
import enum

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://janasevanam:password@postgres:5432/janasevanam")

engine = None
session_maker = None


class Base(DeclarativeBase):
    pass


def get_session():
    """Get a database session."""
    return session_maker()


# ─── Enums ───────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    CLIENT = "client"
    PROVIDER = "provider"
    ADMIN = "admin"


class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


# ─── Models ──────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    google_id = Column(String(255), unique=True, nullable=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    role = Column(SQLEnum(UserRole), default=UserRole.CLIENT)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    provider_profile = relationship("Provider", back_populates="user", uselist=False)
    bookings = relationship("Booking", back_populates="client")


class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    display_name = Column(String(255), nullable=False)
    bio = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    city = Column(String(100), nullable=True)
    address = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    hourly_rate = Column(Float, nullable=True)
    currency = Column(String(3), default="INR")
    rating = Column(Float, default=0.0)
    review_count = Column(Integer, default=0)
    is_verified = Column(Boolean, default=False)
    is_available = Column(Boolean, default=True)
    photos = Column(JSON, nullable=True)  # List of photo URLs
    certifications = Column(JSON, nullable=True)  # List of certs
    working_hours = Column(JSON, nullable=True)  # {"mon": "9:00-18:00", ...}
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="provider_profile")
    category = relationship("Category", back_populates="providers")
    services = relationship("Service", back_populates="provider")
    bookings = relationship("Booking", back_populates="provider")
    reviews = relationship("Review", back_populates="provider")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    name_ru = Column(String(100), nullable=True)
    name_ml = Column(String(100), nullable=True)  # Malayalam
    icon = Column(String(50), nullable=True)  # Font Awesome icon class
    color = Column(String(7), nullable=True)  # Hex color
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

    providers = relationship("Provider", back_populates="category")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_id = Column(Integer, ForeignKey("providers.id"))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)

    provider = relationship("Provider", back_populates="services")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey("users.id"))
    provider_id = Column(Integer, ForeignKey("providers.id"))
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    status = Column(SQLEnum(BookingStatus), default=BookingStatus.PENDING)
    scheduled_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    total_price = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    client = relationship("User", back_populates="bookings")
    provider = relationship("Provider", back_populates="bookings")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_id = Column(Integer, ForeignKey("providers.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)
    rating = Column(Integer, nullable=False)  # 1-5
    text = Column(Text, nullable=True)
    photos = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    provider = relationship("Provider", back_populates="reviews")
    user = relationship("User")


# ─── Init / Close ────────────────────────────────────────────────────────────

async def init_db():
    global engine, session_maker
    engine = create_async_engine(DATABASE_URL, echo=False)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database initialized")


async def close_db():
    global engine
    if engine:
        await engine.dispose()
