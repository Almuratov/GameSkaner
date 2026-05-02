import asyncio
import os
import logging
from aiogram import Bot
import aiofiles

# Telegram bot tokeningiz
TOKEN = "8788029561:AAFWrSLCPQQTCWp9mSg7tZOtiHLvehiDJoA"

# Xabar yuboriladigan chat ID (o'zgartirishingiz kerak!)
# Chat ID ni qanday topish mumkin: @userinfobot ga /start yozing yoki botga biron xabar yuborgach
# https://api.telegram.org/bot<TOKEN>/getUpdates dan ham ko'rishingiz mumkin.
TARGET_CHAT_ID = 8406325971  # <-- O'Z CHAT ID INGIZNI YOZING (butun son)

# Kerakli fayllar ro'yxati
REQUIRED_FILES = [
    "3000.txt",
    "5gol.txt",
    "90gol.txt",
    "cornersDurang.txt",
    "foulsDurang.txt"
]

logging.basicConfig(level=logging.INFO)

async def read_file_content(file_path: str) -> str:
    """Fayl mazmunini asinxron o'qish."""
    try:
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            content = await f.read()
            return content.strip()
    except Exception as e:
        logging.error(f"Faylni o'qishda xato {file_path}: {e}")
        return f"Xatolik: {e}"

async def monitor_and_send():
    """Fayllarni kuzatib, barchasi topilganda xabar yuboradi va dastur to'xtaydi."""
    bot = Bot(token=TOKEN)
    try:
        while True:
            missing = [f for f in REQUIRED_FILES if not os.path.isfile(f)]
            if not missing:
                logging.info("Barcha 5 fayl topildi. Mazmun o'qilmoqda...")
                message_parts = []
                for idx, filename in enumerate(REQUIRED_FILES, start=1):
                    content = await read_file_content(filename)
                    message_parts.append(f"{idx}) {filename} fayl natijasi:\n{content}")
                full_message = "\n\n".join(message_parts)

                await bot.send_message(TARGET_CHAT_ID, full_message)
                logging.info("Xabar muvaffaqiyatli yuborildi.")
                break  # Xabar yuborildi, sikldan chiq
            else:
                logging.info(f"Kutilayotgan fayllar: {', '.join(missing)}")
                await asyncio.sleep(10)  # 10 soniyada bir tekshir
    finally:
        await bot.session.close()
        logging.info("Dastur to'xtatildi.")

def main():
    """Asosiy funksiya: monitoring ishga tushadi va xabar yuborilgach dastur to'xtaydi."""
    if TARGET_CHAT_ID == 123456789:
        print("XATOL: Iltimos, TARGET_CHAT_ID ni o'zgartiring! Chat ID ni qanday olishni yuqoridagi izohdan o'qing.")
        return
    asyncio.run(monitor_and_send())

if __name__ == "__main__":
    main()