import time
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# Natijalar saqlanadigan fayl
OUTPUT_FILE = "Fouls.txt"

def is_live_or_finished(stage_text):
    """O'yinning live yoki finished holatida ekanligini tekshiradi"""
    if not stage_text:
        return False
    
    text_lower = stage_text.lower().strip()
    if text_lower in ["finished", "postponed", "canceled", "awarded", "abandoned"]:
        return True
        
    live_keywords = ["live", "half time", "ht", "1st", "2nd", "et", "pen.", "break"]
    for keyword in live_keywords:
        if keyword in text_lower:
            return True
            
    # Agar faqat raqam yoki raqam+ bo'lsa (masalan, 85, 45+2) - demak LIVE
    if re.match(r'^(\d+(\+\d+)?)$', text_lower):
        return True
        
    return False

def save_fouls_results(match_name, fouls_data, main_match_url, file_handle):
    """Fouls natijalarini faylga yozadi"""
    file_handle.write(f"\n{'='*60}\n")
    file_handle.write(f"O'yin: {match_name}\n")
    file_handle.write(f"URL: {main_match_url}\n")
    file_handle.write(f"Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    file_handle.write(f"{'='*60}\n")
    
    if fouls_data:
        for idx, foul in enumerate(fouls_data, 1):
            file_handle.write(f"H2H #{idx}: {foul['home']} - {foul['away']}\n")
    else:
        file_handle.write("Hech qanday Fouls ma'lumotlari topilmadi.\n")
    
    file_handle.write(f"{'='*60}\n")
    file_handle.flush()

def scroll_to_bottom(driver):
    """Barcha o'yinlar yuklanishi uchun sahifani oxirigacha aylantiradi"""
    print("   ⬇️ Barcha ma'lumotlarni yuklash uchun sahifa skroll qilinmoqda...")
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2) # Yuklanishini kutish
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
    # Yana tepaga qaytamiz
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1)

def expand_all_leagues(driver):
    """Yopiq ligalarni topib ochadi"""
    try:
        expand_buttons = driver.find_elements(By.CSS_SELECTOR, 'svg[data-testid="wcl-icon-action-navigation-arrow-down"]')
        if expand_buttons:
            print(f"   📂 Topilgan yopiq ligalar soni: {len(expand_buttons)}")
            for btn in expand_buttons:
                try:
                    # JS orqali bosish eng ishonchlisi, ustida boshqa narsa bo'lsa ham ishlaydi
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(0.1)
                except:
                    continue
        else:
            print("   ✅ Barcha ligalar allaqachon ochiq.")
    except Exception as e:
        print(f"   ⚠️ Larni ochishda xatolik: {e}")

def get_h2h_fouls(driver, h2h_url):
    """H2H o'yini ichiga kirib Fouls statistikasini oladi"""
    driver.get(h2h_url)
    time.sleep(2)
    
    try:
        # Show more tugmasini qidirish va bosish
        try:
            show_more_btns = driver.find_elements(By.CSS_SELECTOR, 'button.wclButtonLink--detailSummarySection')
            for btn in show_more_btns:
                if "Show more" in btn.text:
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(1)
                    break
        except:
            pass

        # Fouls so'zi ishtirok etgan qatorni to'g'ridan-to'g'ri topish (eng ishonchli usul)
        fouls_row = None
        rows = driver.find_elements(By.CSS_SELECTOR, '.wcl-row_2oCpS')
        for row in rows:
            if "Fouls" in row.text:
                fouls_row = row
                break
                
        if fouls_row:
            home_val = fouls_row.find_element(By.CSS_SELECTOR, '.wcl-homeValue_3Q-7P').text
            away_val = fouls_row.find_element(By.CSS_SELECTOR, '.wcl-awayValue_Y-QR1').text
            
            home_numbers = re.findall(r'\d+', home_val)
            away_numbers = re.findall(r'\d+', away_val)
            
            return {
                'home': home_numbers[0] if home_numbers else home_val.strip(),
                'away': away_numbers[0] if away_numbers else away_val.strip()
            }
        else:
            print("         ⚠️ 'Fouls' qatori topilmadi")
            return None
            
    except Exception as e:
        print("         ⚠️ Ma'lumot olishda xatolik")
        return None

def main():
    print("🚀 Skript boshlandi (Selenium)...")
    print(f"📁 Natijalar '{OUTPUT_FILE}' faylida saqlanadi.\n")
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("FLASHSCORE FOULS STATISTICS (SELENIUM)\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")

    # Chrome brauzer sozlamalari
    chrome_options = Options()
    # chrome_options.add_argument("--headless") # Agar brauzer ko'rinishini xohlamasangiz shu qatorni izohdan chiqaring
    chrome_options.add_argument("--start-maximized")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    wait = WebDriverWait(driver, 10)
    
    try:
        print("🌐 Flashscore.com saytiga o'tilmoqda...")
        driver.get("https://www.flashscore.com/")
        
        # Cookies qabul qilish
        print("🍪 'I Accept' tugmasi qidirilmoqda...")
        try:
            accept_btn = wait.until(EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler")))
            accept_btn.click()
            print("   ✅ 'I Accept' tugmasi bosildi.")
            time.sleep(1)
        except:
            print("   ⚠️ 'I Accept' tugmasi topilmadi yoki allaqachon bosilgan.")

        # Sahifani tayyorlash
        scroll_to_bottom(driver)
        expand_all_leagues(driver)
        time.sleep(2)
        
        # Barcha o'yinlarning URL larini yig'ib olish
        print("\n🔍 O'yinlar tahlil qilinmoqda (URL yig'ish)...")
        match_elements = driver.find_elements(By.CSS_SELECTOR, '.event__match')
        
        target_matches = []
        skipped = 0
        
        for idx, match_elem in enumerate(match_elements):
            try:
                # O'yin holatini olish
                stage_elem = match_elem.find_elements(By.CSS_SELECTOR, '.event__stage--block')
                stage_text = stage_elem[0].text if stage_elem else ""
                
                # O'yin ID sini olish (Masalan: g_1_xyz123 -> xyz123)
                match_id = match_elem.get_attribute("id").split("_")[-1]
                
                home_elem = match_elem.find_elements(By.CSS_SELECTOR, '.event__homeParticipant')
                away_elem = match_elem.find_elements(By.CSS_SELECTOR, '.event__awayParticipant')
                
                home_name = home_elem[0].text if home_elem else "?"
                away_name = away_elem[0].text if away_elem else "?"
                match_name = f"{home_name} vs {away_name}"
                
                if is_live_or_finished(stage_text):
                    skipped += 1
                    status_display = stage_text if stage_text else "Unknown"
                    if stage_text.lower() not in ["finished", "postponed", "canceled"]:
                        status_display = f"LIVE ({stage_text})"
                    print(f"   ⏭️ O'tkazib yuborildi (Id: {match_id}): {match_name} - Holat: {status_display}")
                else:
                    # Faqat boshlanmagan (mos) o'yinlarni ro'yxatga qo'shamiz
                    target_matches.append({
                        'id': match_id,
                        'name': match_name,
                        'status': stage_text,
                        'h2h_main_url': f"https://www.flashscore.com/match/{match_id}/#/h2h/overall",
                        'summary_url': f"https://www.flashscore.com/match/{match_id}/#/match-summary"
                    })
            except Exception as e:
                continue

        print(f"\n📊 Umumiy o'yinlar: {len(match_elements)}")
        print(f"⏭️ O'tkazib yuborilganlar (Finished/Live): {skipped}")
        print(f"🎯 Skaner qilinadigan maqsadli o'yinlar: {len(target_matches)}\n")
        
        # Endi yig'ilgan URL lar bo'yicha kirib chiqamiz
        with open(OUTPUT_FILE, "a", encoding="utf-8") as file_handle:
            for i, match in enumerate(target_matches, 1):
                print(f"{'='*60}")
                print(f"🎯 O'yin #{i}/{len(target_matches)}: {match['name']}")
                
                driver.get(match['h2h_main_url'])
                time.sleep(2)
                
                # H2H dagi oldingi o'yinlarni topish
                h2h_urls = []
                try:
                    # Faqat "Head-to-head matches" blokidagi 3 ta o'yinni olamiz
                    h2h_rows = driver.find_elements(By.CSS_SELECTOR, '.h2h__section .rows a.h2h__row')
                    for row in h2h_rows[:3]:
                        href = row.get_attribute("href")
                        if href:
                            h2h_urls.append(href)
                except:
                    pass
                
                if not h2h_urls:
                    print("   ⚠️ H2H o'yinlari topilmadi")
                    save_fouls_results(match['name'], [], match['summary_url'], file_handle)
                    continue
                
                print(f"   📊 Topilgan H2H o'yinlar soni: {len(h2h_urls)}")
                
                fouls_results = []
                skip_remaining = False
                
                for idx, h2h_url in enumerate(h2h_urls, 1):
                    if skip_remaining:
                        break
                        
                    print(f"\n   🔄 H2H #{idx}/{len(h2h_urls)} skaner qilinmoqda...")
                    
                    # h2h_url odatda #/match-summary bilan tugaydi
                    result = get_h2h_fouls(driver, h2h_url)
                    
                    if result:
                        fouls_results.append(result)
                        print(f"      ✅ Fouls: {result['home']} - {result['away']}")
                    else:
                        fouls_results.append({'home': 'N/A', 'away': 'N/A'})
                        if idx == 1:
                            print(f"      ⚠️ H2H #1 da Fouls yo'q, qolganlari o'tkazib yuborilmoqda...")
                            skip_remaining = True
                
                save_fouls_results(match['name'], fouls_results, match['summary_url'], file_handle)
                print(f"   ✅ Natijalar saqlandi.")

    except Exception as e:
        print(f"\n❌ Kritik xatolik yuz berdi: {e}")
    finally:
        print(f"\n{'='*60}")
        print("✅ Dastur o'z ishini yakunladi!")
        print(f"📁 Barcha natijalar '{OUTPUT_FILE}' faylida mavjud.")
        driver.quit()

if __name__ == "__main__":
    main()