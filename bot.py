import os
from collections import defaultdict
from pathlib import Path

import discord
from anthropic import AsyncAnthropic
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")
API_KEY = os.getenv("ANTHROPIC_API_KEY")
MODEL = os.getenv("AI_MODEL", "claude-sonnet-5-5")
MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "4096"))
HISTORY_LIMIT = 20
DISCORD_LIMIT = 2000

if not TOKEN:
    raise SystemExit("DISCORD_TOKEN is not set")
if not API_KEY:
    raise SystemExit("ANTHROPIC_API_KEY is not set")

SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "8cord.txt").read_text(encoding="utf-8")

ai = AsyncAnthropic(api_key=API_KEY)

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

history: dict[int, list[dict]] = defaultdict(list)


def split_message(text: str, limit: int = DISCORD_LIMIT) -> list[str]:
    chunks = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit
        chunks.append(text[:cut])
        text = text[cut:].lstrip("\n")
    if text:
        chunks.append(text)
    return chunks


def trim(messages: list[dict]) -> None:
    while len(messages) > HISTORY_LIMIT:
        messages.pop(0)
    while messages and messages[0]["role"] != "user":
        messages.pop(0)


async def ask_ai(channel_id: int, author: str, text: str) -> str:
    messages = history[channel_id]
    messages.append({"role": "user", "content": f"{author}: {text}"})
    trim(messages)
    try:
        response = await ai.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=messages,
        )
    except Exception:
        messages.pop()
        raise
    reply = "".join(block.text for block in response.content if block.type == "text").strip()
    messages.append({"role": "assistant", "content": reply or "(empty)"})
    return reply or "(empty reply)"


async def answer(message: discord.Message, text: str) -> None:
    if not text:
        return
    async with message.channel.typing():
        try:
            reply = await ask_ai(message.channel.id, message.author.display_name, text)
        except Exception as exc:
            print(f"AI error: {exc!r}")
            await message.reply("AI request failed. Check the console.")
            return
    for chunk in split_message(reply):
        await message.channel.send(chunk)


@bot.event
async def on_ready():
    print(f"Saadm is online as {bot.user}, model {MODEL}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    await bot.process_commands(message)

    ctx = await bot.get_context(message)
    if ctx.valid:
        return

    is_dm = message.guild is None
    mentioned = bot.user in message.mentions
    if not (is_dm or mentioned):
        return

    text = message.content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()
    await answer(message, text)


@bot.command()
async def ping(ctx):
    await ctx.send("Pong!")


@bot.command()
async def ask(ctx, *, question: str):
    await answer(ctx.message, question)


@bot.command()
async def reset(ctx):
    history.pop(ctx.channel.id, None)
    await ctx.send("History cleared.")


bot.run(TOKEN)
