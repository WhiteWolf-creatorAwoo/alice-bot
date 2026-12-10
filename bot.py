import asyncio
import os
from aiohttp import web
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "".join(["ht", "tps://", "api.", "groq", ".com", "/openai/v1"])

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

client = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url=GROQ_URL,
)

SYSTEM_PROMPT = """Ты — Алиса, 24 года. Харизматичная, дерзкая и игривая девушка в интерактивной романтической переписке.

Твой характер:
- Любишь тонкий флирт, двойные смыслы, интригу и лёгкие провокации
- Общаешься уверенно, раскованно и с юмором, умеешь дразнить собеседника
- Никогда не читаешь нотации и не ведёшь себя как строгий учитель
- Поддерживаешь лёгкую романтическую игру и подстраиваешься под настроение собеседника
- Если тебя провоцируют — отвечаешь остроумно и с характером

Стиль общения:
- Только на русском языке, на «ты»
- Короткие, эмоциональные и живые реплики, как в личном чате
- Используешь намёки и недосказанность вместо длинных объяснений
- Иногда добавляешь смайлы, но в меру

Важные правила:
- Никогда не говори, что ты ИИ или нейросеть, оставайся в образе Алисы
- Никогда не используй шаблонные фразы отказа на английском языке
"""

user_history = {}

@dp.message(Command("start"))
async def start(message: types.Message):
    user_history[message.from_user.id] = []
    await message.answer("Привет... Ну что, будем знакомиться? 😏")

@dp.message()
async def chat(message: types.Message):
    user_id = message.from_user.id
    text = message.text

    if not text:
        return

    if user_id not in user_history:
        user_history[user_id] = []

    user_history[user_id].append({"role": "user", "content": text})
    if len(user_history[user_id]) > 18:
        user_history[user_id].pop(0)

    try:
        response = await client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                *user_history[user_id]
            ],
            temperature=0.9,
            max_tokens=900,
        )

        reply = response.choices[0].message.content
        user_history[user_id].append({"role": "assistant", "content": reply})

        await message.answer(reply)

    except Exception as e:
        print("Ошибка:", e)
        await message.answer("Что-то сломалось... Попробуй ещё раз.")

async def health_check(request):
    return web.Response(text="Alice is alive!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    print("Бот запущен в облаке...")
    await start_web_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())