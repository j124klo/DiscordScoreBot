import discord
from discord import app_commands
from dotenv import load_dotenv
import os
from typing import Optional

# === Konfiguracja ===
load_dotenv()
token = os.getenv("DISCORD_TOKEN")
discord_id = os.getenv("GUILD_ID")
SCORES_FILE = "scores.txt"

# === Pomocnicze funkcje ===
def load_scores():
    scores = {}
    day_count = 1
    if not os.path.exists(SCORES_FILE):
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            f.write("1\n")
        return day_count, scores

    with open(SCORES_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()
        if lines:
            try:
                day_count = int(lines[0].strip())
            except ValueError:
                day_count = 1
        for line in lines[1:]:
            parts = line.strip().split(":")
            if len(parts) == 2:
                name, pts = parts
                try:
                    scores[name] = int(pts)
                except ValueError:
                    continue
    return day_count, scores


def save_scores(day_count, scores):
    with open(SCORES_FILE, "w", encoding="utf-8") as f:
        f.write(f"{day_count}\n")
        for name, pts in scores.items():
            f.write(f"{name}:{pts}\n")


def format_scores(day_count, scores):
    if not scores:
        return f"📄 Dzień: {day_count}\nBrak wyników."
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    lines = [f"📅 Dzień: {day_count}", "🏆 **Wyniki:**"]
    for name, pts in sorted_scores:
        lines.append(f"{name}: {pts}")
    return "\n".join(lines)


# === Klasa bota ===
class MyBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def on_ready(self):
        guild = discord.Object(id=discord_id)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print(f"✅ Zalogowano jako {self.user} (ID: {self.user.id})")
        print(f"💬 Komendy zsynchronizowane z serwerem {discord_id}")


bot = MyBot()


# === /set_score ===
@bot.tree.command(name="set_score", description="Ustaw wynik użytkownika.")
@app_commands.describe(nick="Wybierz członka serwera", points="Liczba punktów do ustawienia")
async def set_score(interaction: discord.Interaction, nick: discord.Member, points: int):
    day_count, scores = load_scores()
    scores[nick.display_name] = points
    save_scores(day_count, scores)
    await interaction.response.send_message(
        f"✅ Ustawiono wynik użytkownika **{nick.display_name}** na **{points}** punktów."
    )


# === /score ===
@bot.tree.command(name="score", description="Zarządzaj punktami lub wyświetl wyniki.")
@app_commands.describe(
    plus1="Dodaj punkt dla użytkownika 1",
    plus2="Dodaj punkt dla użytkownika 2",
    plus3="Dodaj punkt dla użytkownika 3",
    plus4="Dodaj punkt dla użytkownika 4",
    plus5="Dodaj punkt dla użytkownika 5",
    minus1="Odejmij punkt użytkownikowi 1",
    minus2="Odejmij punkt użytkownikowi 2",
    minus3="Odejmij punkt użytkownikowi 3",
    minus4="Odejmij punkt użytkownikowi 4",
    minus5="Odejmij punkt użytkownikowi 5",
    day_count="Ustaw licznik dni (użyj tylko raz)",
)
async def score(
    interaction: discord.Interaction,
    plus1: Optional[discord.Member] = None,
    plus2: Optional[discord.Member] = None,
    plus3: Optional[discord.Member] = None,
    plus4: Optional[discord.Member] = None,
    plus5: Optional[discord.Member] = None,
    minus1: Optional[discord.Member] = None,
    minus2: Optional[discord.Member] = None,
    minus3: Optional[discord.Member] = None,
    minus4: Optional[discord.Member] = None,
    minus5: Optional[discord.Member] = None,
    day_count: Optional[int] = None,
):
    current_day, scores = load_scores()

    # Aktualizacja day_count
    if day_count is not None:
        current_day = day_count

    # Lista użytkowników do +1 i -1
    plus_list = [m for m in [plus1, plus2, plus3, plus4, plus5] if m is not None]
    minus_list = [m for m in [minus1, minus2, minus3, minus4, minus5] if m is not None]

    for member in plus_list:
        scores[member.display_name] = scores.get(member.display_name, 0) + 1
    for member in minus_list:
        scores[member.display_name] = scores.get(member.display_name, 0) - 1

    save_scores(current_day, scores)
    message = format_scores(current_day, scores)
    await interaction.response.send_message(message)


# --- dodatkowe importy ---
from aiohttp import web
import asyncio

# --- funkcja uruchamiająca prosty endpoint ---
async def start_webserver():
    async def handle(request):
        return web.Response(text="OK")
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 10000)))
    await site.start()
    print("🌐 Webserver started on port", os.environ.get("PORT", 10000))

# --- uruchomienie bota i webservera równolegle ---
async def main_async():
    # start webserver as task
    await start_webserver()
    # następnie zaloguj bota (użyj .start, nie .run)
    await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("Stopping...")

