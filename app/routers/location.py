"""Location-based search — GPS coordinates + Indian pincode"""
import httpx
from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/search")
async def location_search(
    lat: float | None = None,
    lon: float | None = None,
    pincode: str | None = None,
    city: str | None = None,
    radius_km: float = 25,
    category: int | None = None,
):
    """
    Search providers by location.
    Priority: GPS coords > pincode > city name
    """
    from app.models.database import get_session, Provider
    from sqlalchemy import select, and_

    search_location = None

    # 1. GPS coordinates (most accurate)
    if lat and lon:
        search_location = {"type": "gps", "lat": lat, "lon": lon, "radius": radius_km}
        # Haversine formula for nearby providers
        async with get_session() as session:
            result = await session.execute(
                select(Provider).where(
                    and_(
                        Provider.is_available == True,
                        Provider.latitude.isnot(None),
                        Provider.longitude.isnot(None),
                    )
                )
            )
            providers = result.scalars().all()

            # Filter by distance
            nearby = []
            for p in providers:
                dist = haversine(lat, lon, p.latitude, p.longitude)
                if dist <= radius_km:
                    nearby.append({**provider_to_dict(p), "distance_km": round(dist, 1)})

            nearby.sort(key=lambda x: x["distance_km"])
            return {"query": search_location, "results": nearby[:50]}

    # 2. Pincode lookup
    if pincode:
        coords = PINCODE_COORDS.get(pincode)
        if coords:
            return await location_search(
                lat=coords["lat"], lon=coords["lon"],
                radius_km=radius_km, category=category
            )
        else:
            # Fallback: search by pincode string in address
            async with get_session() as session:
                result = await session.execute(
                    select(Provider).where(
                        Provider.is_available == True,
                        Provider.address.ilike(f"%{pincode}%")
                    )
                )
                providers = result.scalars().all()
                return {
                    "query": {"type": "pincode", "value": pincode},
                    "results": [provider_to_dict(p) for p in providers]
                }

    # 3. City name
    if city:
        async with get_session() as session:
            result = await session.execute(
                select(Provider).where(
                    Provider.is_available == True,
                    Provider.city.ilike(f"%{city}%")
                )
            )
            providers = result.scalars().all()
            return {
                "query": {"type": "city", "value": city},
                "results": [provider_to_dict(p) for p in providers]
            }

    return {"query": None, "results": [], "hint": "Provide lat+lon, pincode, or city"}


def haversine(lat1, lon1, lat2, lon2):
    """Calculate distance between two GPS points in km."""
    import math
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), sqrt(1 - a))


def sqrt(x):
    return x ** 0.5


def provider_to_dict(p):
    return {
        "id": p.id,
        "name": p.display_name,
        "bio": p.bio,
        "city": p.city,
        "category_id": p.category_id,
        "rating": p.rating,
        "review_count": p.review_count,
        "hourly_rate": p.hourly_rate,
        "is_verified": p.is_verified,
    }


# ─── Indian Pincode Coordinates (major cities) ───────────────────────────────

PINCODE_COORDS = {
    # Kochi
    "682001": {"lat": 9.9312, "lon": 76.2673}, "682002": {"lat": 9.9350, "lon": 76.2600},
    "682011": {"lat": 9.9600, "lon": 76.2800}, "682016": {"lat": 9.9700, "lon": 76.2900},
    "682018": {"lat": 9.9800, "lon": 76.3000}, "682021": {"lat": 9.9900, "lon": 76.3100},
    "682024": {"lat": 10.0000, "lon": 76.3200}, "682030": {"lat": 10.0100, "lon": 76.3300},
    # Mumbai
    "400001": {"lat": 18.9388, "lon": 72.8354}, "400002": {"lat": 18.9400, "lon": 72.8300},
    "400050": {"lat": 19.0760, "lon": 72.8777}, "400070": {"lat": 19.1000, "lon": 72.8500},
    "400076": {"lat": 19.1133, "lon": 72.8689}, "400080": {"lat": 19.1200, "lon": 72.8400},
    # Delhi
    "110001": {"lat": 28.6353, "lon": 77.2250}, "110002": {"lat": 28.6400, "lon": 77.2300},
    "110011": {"lat": 28.6600, "lon": 77.2100}, "110016": {"lat": 28.5500, "lon": 77.2000},
    "110020": {"lat": 28.5800, "lon": 77.1900}, "110085": {"lat": 28.7000, "lon": 77.1500},
    # Bangalore
    "560001": {"lat": 12.9716, "lon": 77.5946}, "560002": {"lat": 12.9600, "lon": 77.6000},
    "560034": {"lat": 12.9300, "lon": 77.6200}, "560066": {"lat": 13.0300, "lon": 77.5700},
    "560076": {"lat": 12.9100, "lon": 77.6500}, "560100": {"lat": 12.9000, "lon": 77.6000},
    # Chennai
    "600001": {"lat": 13.0827, "lon": 80.2707}, "600002": {"lat": 13.0900, "lon": 80.2800},
    "600040": {"lat": 13.0500, "lon": 80.2400}, "600100": {"lat": 13.0300, "lon": 80.2200},
    # Hyderabad
    "500001": {"lat": 17.3850, "lon": 78.4867}, "500002": {"lat": 17.3700, "lon": 78.4900},
    "500034": {"lat": 17.4200, "lon": 78.4500}, "500081": {"lat": 17.4400, "lon": 78.3900},
    # Kolkata
    "700001": {"lat": 22.5726, "lon": 88.3639}, "700002": {"lat": 22.5600, "lon": 88.3700},
    "700019": {"lat": 22.5200, "lon": 88.3800}, "700091": {"lat": 22.5800, "lon": 88.3500},
    # Thiruvananthapuram
    "695001": {"lat": 8.5241, "lon": 76.9366}, "695002": {"lat": 8.5100, "lon": 76.9400},
    "695009": {"lat": 8.5000, "lon": 76.9500}, "695011": {"lat": 8.4900, "lon": 76.9300},
    # Kozhikode
    "673001": {"lat": 11.2588, "lon": 75.7804}, "673002": {"lat": 11.2700, "lon": 75.7900},
    "673004": {"lat": 11.2800, "lon": 75.8000}, "673016": {"lat": 11.2600, "lon": 75.7700},
}
