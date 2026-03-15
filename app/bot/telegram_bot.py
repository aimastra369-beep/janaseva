"""JanaSeva Telegram Bot — Search providers via Telegram"""
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import httpx

API_URL = os.getenv("API_URL", "http://localhost:8000")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ─── Commands ────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🙏 *Welcome to JanaSeva!*\n\n"
        "Find trusted local service providers in India.\n\n"
        "*How to search:*\n"
        "📍 Send your location → find nearby providers\n"
        "🔢 Send a pincode → search by area\n"
        "🏙 Send a city name → search by city\n"
        "🔍 `/search plumber Kochi` → search by keyword\n\n"
        "*Quick categories:*\n"
        "🔧 Home & Garden\n"
        "🎓 Tutors & Education\n"
        "💆 Health & Wellness\n"
        "💇 Beauty & Style\n"
        "📸 Events & Photography\n"
        "🔧 Repairs & Auto",
        parse_mode="Markdown"
    )


async def cmd_search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Search providers: /search plumber Kochi"""
    if not ctx.args:
        await update.message.reply_text("Usage: `/search <what> <where>`\nExample: `/search plumber Kochi`",
                                         parse_mode="Markdown")
        return

    query = " ".join(ctx.args)
    msg = await update.message.reply_text(f"🔍 Searching: {query}...")

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{API_URL}/api/providers", params={"q": query}, timeout=10)
            data = resp.json()

        items = data.get("items", [])
        if not items:
            await msg.edit_text(f"😔 No results for: {query}\n\nTry a different search or location.")
            return

        text = f"🔍 *Results for: {query}*\n\n"
        for p in items[:10]:
            stars = "⭐" * int(p.get("rating", 0) or 0)
            verified = "✅" if p.get("is_verified") else ""
            text += f"👤 *{p['name']}* {verified}\n"
            text += f"   📍 {p.get('city', 'India')} | {stars} ({p.get('review_count', 0)} reviews)\n"
            if p.get('hourly_rate'):
                text += f"   💰 {p['hourly_rate']} INR/hour\n"
            text += "\n"

        text += f"\n📊 {len(items)} providers found"
        await msg.edit_text(text, parse_mode="Markdown")

    except Exception as e:
        await msg.edit_text(f"❌ Search error: {str(e)[:100]}")


# ─── Location Handler ────────────────────────────────────────────────────────

async def handle_location(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle GPS location share."""
    loc = update.message.location
    lat, lon = loc.latitude, loc.longitude

    msg = await update.message.reply_text(f"📍 Searching providers near your location...")

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{API_URL}/api/location/search",
                                   params={"lat": lat, "lon": lon, "radius_km": 25},
                                   timeout=10)
            data = resp.json()

        results = data.get("results", [])
        if not results:
            await msg.edit_text("😔 No providers found nearby.\n\nTry expanding your search or send a city name.")
            return

        text = f"📍 *Providers near you* ({len(results)} found)\n\n"
        for p in results[:10]:
            dist = f"{p.get('distance_km', '?')} km" if 'distance_km' in p else ""
            stars = "⭐" * int(p.get("rating", 0) or 0)
            verified = "✅" if p.get("is_verified") else ""
            text += f"👤 *{p['name']}* {verified}\n"
            text += f"   📍 {p.get('city', '')} {dist} | {stars}\n"
            if p.get('hourly_rate'):
                text += f"   💰 {p['hourly_rate']} INR/hour\n"
            text += "\n"

        await msg.edit_text(text, parse_mode="Markdown")

    except Exception as e:
        await msg.edit_text(f"❌ Error: {str(e)[:100]}")


# ─── Text Handler (city names, pincodes, search queries) ─────────────────────

async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle text messages — detect pincodes, city names, or search queries."""
    text = update.message.text.strip()

    # Detect Indian pincode (6 digits)
    if text.isdigit() and len(text) == 6:
        msg = await update.message.reply_text(f"🔍 Searching pincode {text}...")
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{API_URL}/api/location/search",
                                       params={"pincode": text}, timeout=10)
                data = resp.json()

            results = data.get("results", [])
            if not results:
                await msg.edit_text(f"😔 No providers found in pincode {text}.\n\nTry a nearby pincode or city name.")
                return

            text_out = f"📍 *Providers in {text}* ({len(results)} found)\n\n"
            for p in results[:10]:
                stars = "⭐" * int(p.get("rating", 0) or 0)
                text_out += f"👤 *{p['name']}* | 📍 {p.get('city', '')} {stars}\n"
                if p.get('hourly_rate'):
                    text_out += f"   💰 {p['hourly_rate']} INR/hour\n"
                text_out += "\n"

            await msg.edit_text(text_out, parse_mode="Markdown")

        except Exception as e:
            await msg.edit_text(f"❌ Error: {str(e)[:100]}")
        return

    # Detect city name (if it's a known city)
    KNOWN_CITIES = ["kochi", "mumbai", "delhi", "bangalore", "chennai", "hyderabad",
                     "kolkata", "thiruvananthapuram", "kozhikode", "thrissur", "ernakulam"]
    if text.lower() in KNOWN_CITIES:
        msg = await update.message.reply_text(f"🏙 Searching in {text}...")
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(f"{API_URL}/api/providers",
                                       params={"city": text}, timeout=10)
                data = resp.json()

            items = data.get("items", [])
            text_out = f"🏙 *Providers in {text}* ({len(items)} found)\n\n"
            for p in items[:10]:
                stars = "⭐" * int(p.get("rating", 0) or 0)
                text_out += f"👤 *{p['name']}* | {stars}\n"
                if p.get('hourly_rate'):
                    text_out += f"   💰 {p['hourly_rate']} INR/hour\n"
                text_out += "\n"

            await msg.edit_text(text_out, parse_mode="Markdown")
        except Exception as e:
            await msg.edit_text(f"❌ Error: {str(e)[:100]}")
        return

    # General search query
    msg = await update.message.reply_text(f"🔍 Searching: {text}...")
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{API_URL}/api/providers",
                                   params={"q": text}, timeout=10)
            data = resp.json()

        items = data.get("items", [])
        if not items:
            await msg.edit_text(f"😔 No results for: {text}")
            return

        text_out = f"🔍 *Results for: {text}*\n\n"
        for p in items[:10]:
            stars = "⭐" * int(p.get("rating", 0) or 0)
            text_out += f"👤 *{p['name']}* | 📍 {p.get('city', '')} {stars}\n"
            text_out += "\n"

        await msg.edit_text(text_out, parse_mode="Markdown")
    except Exception as e:
        await msg.edit_text(f"❌ Error: {str(e)[:100]}")


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    if not BOT_TOKEN:
        print("❌ Set TELEGRAM_BOT_TOKEN in .env")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("search", cmd_search))
    app.add_handler(MessageHandler(filters.LOCATION, handle_location))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("🤖 JanaSeva Telegram Bot starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
