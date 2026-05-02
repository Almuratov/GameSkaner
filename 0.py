import asyncio
from datetime import datetime

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

# Playwright
from playwright.async_api import async_playwright

# Selenium
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options


# ===================== CONFIG =====================
TOKEN = "8540745425:AAFok_RN4FMoPRDADh0LiLf8vIRFYL2dK-U"
USER_ID = 8406325971


# ===================== PLAYWRIGHT =====================
async def get_games_playwright():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto("https://www.flashscore.com/basketball/")

        try:
            await page.click("#onetrust-accept-btn-handler", timeout=3000)
        except:
            pass

        await page.wait_for_selector(".event__match", timeout=10000)

        matches = await page.query_selector_all(".event__match")

        games = []

        for m in matches:
            try:
                # Bosqich (playoff) o‘yinlarini o‘tkazib yuborish
                stage = await m.query_selector(".event__stage")
                if stage:
                    continue

                time_el = await m.query_selector(".event__time")
                if not time_el:
                    continue

                time_text = (await time_el.inner_text()).strip()

                home_el = await m.query_selector(".event__participant--home")
                away_el = await m.query_selector(".event__participant--away")
                if not home_el or not away_el:
                    continue

                home = await home_el.inner_text()
                away = await away_el.inner_text()

                games.append((time_text, f"{home} vs {away}"))

            except:
                continue

        await browser.close()
        return games


# ===================== SELENIUM (sinxron) =====================
def get_games_selenium_sync():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")

    driver = webdriver.Chrome(options=options)

    try:
        wait = WebDriverWait(driver, 10)
        driver.get("https://www.flashscore.com/basketball/")

        try:
            wait.until(
                EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler"))
            ).click()
        except:
            pass

        wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".event__match")))
        matches = driver.find_elements(By.CSS_SELECTOR, ".event__match")

        games = []

        for m in matches:
            try:
                if m.find_elements(By.CSS_SELECTOR, ".event__stage"):
                    continue

                time_el = m.find_elements(By.CSS_SELECTOR, ".event__time")
                if not time_el:
                    continue

                time_text = time_el[0].text.strip()

                home = m.find_element(By.CSS_SELECTOR, ".event__participant--home").text
                away = m.find_element(By.CSS_SELECTOR, ".event__participant--away").text

                games.append((time_text, f"{home} vs {away}"))

            except:
                continue

        return games

    finally:
        driver.quit()


async def get_games_selenium():
    """Selenium ni asyncio threadda ishlatish"""
    return await asyncio.to_thread(get_games_selenium_sync)


# ===================== HYBRID =====================
async def get_games():
    try:
        print("Playwright ishlayapti...")
        games = await get_games_playwright()

        if games:
            return games
        else:
            raise Exception("Playwright bo‘sh qaytdi")

    except Exception as e:
        print("Playwright xato:", e)
        print("Seleniumga o'tyapti...")

        return await get_games_selenium()


# ===================== VAQTNI SARALASH =====================
def parse_time_or_max(time_str: str):
    """Vaqtni datetime ob'ektiga aylantiradi, agar bo'lmasa datetime.max qaytaradi"""
    time_str = time_str.strip()
    # Faqat HH:MM formatini qabul qilamiz
    if time_str and time_str[0].isdigit() and ':' in time_str:
        try:
            return datetime.strptime(time_str, "%H:%M")
        except:
            pass
    # LIVE, FT, yoki boshqa matnlar -> eng oxiriga qo'yamiz
    return datetime.max


def sort_games(games):
    """O‘yinlarni vaqt bo‘yicha saralaydi"""
    return sorted(games, key=lambda x: parse_time_or_max(x[0]))


# ===================== GURUHLASH VA XABAR =====================
def group_games(games):
    """Saralangan o‘yinlar ro‘yxatini vaqt guruhlariga ajratadi (tartib saqlanadi)"""
    groups = {}
    for i, (time, game) in enumerate(games, 1):
        text = f"{i}# -- {time} --\n{game}"
        groups.setdefault(time, []).append(text)
    return groups


def build_message(groups, sorted_times):
    """Guruhlarni berilgan vaqtlar tartibida chiqaradi"""
    colors = ["🔴", "🟢", "🔵", "🟡", "🟣"]
    message = ""

    for idx, time in enumerate(sorted_times):
        color = colors[idx % len(colors)]
        message += f"<b>{color} {time} dagi o‘yinlar:</b>\n\n"
        for match in groups[time]:
            message += match + "\n\n"

    return message


# ===================== XAVFSIZ YUBORISH (qatorlarni buzmaydi) =====================
async def send_long_message(bot, user_id, text):
    """Matnni 4096 belgidan oshsa, qator chegarasida bo‘laklaydi"""
    max_len = 4096
    if len(text) <= max_len:
        await bot.send_message(user_id, text)
        return

    lines = text.splitlines(keepends=True)
    parts = []
    current_part = ""

    for line in lines:
        if len(current_part) + len(line) > max_len:
            parts.append(current_part)
            current_part = line
        else:
            current_part += line

    if current_part:
        parts.append(current_part)

    for part in parts:
        await bot.send_message(user_id, part)
        await asyncio.sleep(0.2)  # flood chegarasiga urilmaslik uchun


# ===================== MAIN =====================
async def main():
    games = await get_games()

    if not games:
        text = "❌ O'yin topilmadi"
        async with Bot(
            token=TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        ) as bot:
            await bot.send_message(USER_ID, text)
        return

    # Saralash
    sorted_games = sort_games(games)

    # Guruhlash
    groups = group_games(sorted_games)

    # Guruhlarga kiruvchi vaqtlarni saralangan o‘yinlar asosida tartiblash
    # (groups dict kalitlari, lekin tartibni sorted_games dan olamiz)
    seen_times = []
    for time, _ in sorted_games:
        if time not in seen_times:
            seen_times.append(time)

    # Xabar tayyorlash
    text = build_message(groups, seen_times)

    async with Bot(
        token=TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    ) as bot:
        await send_long_message(bot, USER_ID, text)


if __name__ == "__main__":
    asyncio.run(main())