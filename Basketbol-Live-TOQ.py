import asyncio
import time
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from aiogram import Bot

# --- SOZLAMALAR ---
API_TOKEN = "8613491177:AAFBvQPAOfbRJ7XZa789dKiJZQ_p-zkaVuw"
CHAT_ID = "8406325971"

bot = Bot(token=API_TOKEN)
sent_matches = set() # Yuborilganlarni saqlash
match_counter = 0    

def is_odd(home_score, away_score):
    try:
        return (int(home_score) + int(away_score)) % 2 != 0
    except:
        return False

def scan_website(driver):
    global match_counter
    driver.refresh()
    time.sleep(5) 

    results_to_send = []

    try:
        rows = driver.find_elements(By.CSS_SELECTOR, "div.event__match--live")
        
        for row in rows:
            try:
                # 1. O'yinning unikal Flashscore ID-sini olamiz (masalan: g_3_abc123)
                raw_id = row.get_attribute("id") 
                
                # 2. O'yin nomi
                name = row.find_element(By.CSS_SELECTOR, "a.eventRowLink").get_attribute("aria-label")
                match_name = name.split(',')[0] if ',' in name else name

                # 3. Vaqt (bosqich)
                try:
                    full_stage = row.find_element(By.CSS_SELECTOR, ".event__stage--block").text
                except:
                    full_stage = "LIVE"

                # Vaqt ichidagi daqiqalarni olib tashlaymiz (faqat asosiy bosqich nomini qoldiramiz)
                # Masalan: "3rd Quarter 2'" -> "3rd Quarter"
                if "1st Quarter" in full_stage: stage_key = "1Q"
                elif "2nd Quarter" in full_stage: stage_key = "2Q"
                elif "3rd Quarter" in full_stage: stage_key = "3Q"
                elif "4th Quarter" in full_stage: stage_key = "4Q"
                elif "Half Time" in full_stage: stage_key = "HT"
                else: stage_key = "LIVE"

                # 4. Choraklar ballari
                def get_pts(q_num):
                    h = row.find_elements(By.CSS_SELECTOR, f".event__part--home.event__part--{q_num}")
                    a = row.find_elements(By.CSS_SELECTOR, f".event__part--away.event__part--{q_num}")
                    return h[0].text if h else "", a[0].text if a else ""

                q1_h, q1_a = get_pts(1)
                q2_h, q2_a = get_pts(2)
                q3_h, q3_a = get_pts(3)
                q4_h, q4_a = get_pts(4)

                send_signal = False

                # === ALGORITM SHARTLARI ===
                if stage_key == "HT":
                    if q1_h and q2_h and is_odd(q1_h, q1_a) and is_odd(q2_h, q2_a):
                        send_signal = True

                elif stage_key == "3rd Quarter" or stage_key == "3Q":
                    if q1_h and q2_h and is_odd(q1_h, q1_a) and is_odd(q2_h, q2_a):
                        send_signal = True

                elif stage_key == "4th Quarter" or stage_key == "4Q":
                    if q1_h and q2_h and q3_h and is_odd(q1_h, q1_a) and is_odd(q2_h, q2_a) and is_odd(q3_h, q3_a):
                        send_signal = True

                # === TAKRORLANMASLIKNI TEKSHIRISH ===
                if send_signal:
                    # ID endi o'yinning original IDsi va bosqich nomidan iborat
                    # Masalan: "g_3_V45x_HT" yoki "g_3_V45x_3Q"
                    unique_id = f"{raw_id}_{stage_key}"
                    
                    if unique_id not in sent_matches:
                        sent_matches.add(unique_id)
                        match_counter += 1
                        
                        scores = row.find_elements(By.CSS_SELECTOR, ".event__score")
                        total_score = f"{scores[0].text} - {scores[1].text}" if len(scores) >= 2 else "?"

                        msg = f"{match_counter}#\n"
                        msg += f"🏀 {match_name}\n"
                        msg += f"📊 Umumiy: {total_score}\n"
                        msg += f"⏱ {full_stage}\n"
                        if q1_h: msg += f"1Q: {q1_h} - {q1_a}\n"
                        if q2_h: msg += f"2Q: {q2_h} - {q2_a}\n"
                        if q3_h: msg += f"3Q: {q3_h} - {q3_a}\n"
                        if q4_h: msg += f"4Q: {q4_h} - {q4_a}\n"
                        
                        results_to_send.append(msg)

            except Exception:
                continue

    except Exception as e:
        print(f"Xato: {e}")
        
    return results_to_send

async def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    driver = webdriver.Chrome(options=options)
    driver.get("https://www.flashscore.com/basketball/")
    await asyncio.sleep(5)
    
    print("Skaner ishga tushdi (Takrorlanish filtri yoqilgan)...")

    try:
        while True:
            messages = await asyncio.to_thread(scan_website, driver)
            
            for msg in messages:
                try:
                    await bot.send_message(CHAT_ID, msg)
                    # Konsolga qisqa ma'lumot chiqarish
                    match_info = msg.splitlines()[1]
                    print(f"✅ Yuborildi: {match_info}")
                except Exception as e:
                    print(f"Bot yuborishda xato: {e}")
            
            await asyncio.sleep(5) 
            
    finally:
        driver.quit()

if __name__ == "__main__":
    asyncio.run(main())