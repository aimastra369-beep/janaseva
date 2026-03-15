import asyncio
import asyncpg

async def seed():
    conn = await asyncpg.connect(
        host="localhost", port=5432,
        user="janaseva", password="janaseva123",
        database="janaseva"
    )
    
    categories = [
        ("Home & Garden", "Дом и сад", "വീടും തോട്ടവും", "fa-solid fa-house-chimney-window", "#14B8A6", 1),
        ("Tutors & Education", "Репетиторы", "അധ്യാപകർ", "fa-solid fa-graduation-cap", "#F59E0B", 2),
        ("Health & Wellness", "Здоровье", "ആരോഗ്യം", "fa-solid fa-heart-pulse", "#22C55E", 3),
        ("Beauty & Style", "Красота", "സൗന്ദര്യം", "fa-solid fa-wand-magic-sparkles", "#06B6D4", 4),
        ("Creatives & Events", "Мероприятия", "ഇവന്റുകൾ", "fa-solid fa-camera-retro", "#6366F1", 5),
        ("Repairs & Auto", "Ремонт", "റിപ്പയർ", "fa-solid fa-screwdriver-wrench", "#3B82F6", 6),
        ("Business & Tech", "Бизнес", "ബിസിനസ്സ്", "fa-solid fa-briefcase", "#F43F5E", 7),
        ("Lessons & Hobbies", "Хобби", "ഹോബികൾ", "fa-solid fa-palette", "#F97316", 8),
        ("Family & Pets", "Семья", "കുടുംബം", "fa-solid fa-people-roof", "#84CC16", 9),
        ("Transport", "Транспорт", "ഗതാഗതം", "fa-solid fa-truck-fast", "#3B82F6", 10),
        ("Legal & Finance", "Юристы", "നിയമം", "fa-solid fa-scale-balanced", "#8B5CF6", 11),
        ("Digital Services", "Цифровые услуги", "ഡിജിറ്റൽ", "fa-solid fa-laptop-code", "#D946EF", 12),
    ]
    
    for name, name_ru, name_ml, icon, color, sort in categories:
        await conn.execute(
            """INSERT INTO categories (name, name_ru, name_ml, icon, color, sort_order, is_active)
               VALUES ($1, $2, $3, $4, $5, $6, true)
               ON CONFLICT DO NOTHING""",
            name, name_ru, name_ml, icon, color, sort
        )
    
    count = await conn.fetchval("SELECT COUNT(*) FROM categories")
    print(f"✅ {count} categories seeded")
    await conn.close()

asyncio.run(seed())
