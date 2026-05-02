import asyncio
from playwright.async_api import async_playwright
from datetime import datetime
import os

# Natijalar saqlanadigan fayl
OUTPUT_FILE = "h2h_3000.txt"

async def save_h2h_results(match_name, h2h_data):
    """H2H natijalarini soddaroq formatda faylga yozadi"""
    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        # O'yin nomi
        f.write(f"\n{match_name}\n")
        
        # Faqat hisoblarni yozish (har bir qatorga bitta natija)
        for row in h2h_data:
            f.write(f"{row['score']}\n")
        
        # Agar H2H ma'lumotlari bo'lmasa
        if not h2h_data:
            f.write("Hech qanday H2H ma'lumotlari topilmadi.\n")

async def expand_all_leagues(page):
    """Barcha ligalarni ochish (Show all matches)"""
    try:
        buttons = await page.query_selector_all('[aria-label="Hide all matches of this league!"]')
        print(f"   📂 Topilgan ligalar soni: {len(buttons)}")
        
        for button in buttons:
            try:
                is_expanded = await button.get_attribute("aria-expanded")
                if is_expanded == "false":
                    await button.click()
                    await asyncio.sleep(0.2)
            except:
                pass
        
        show_buttons = await page.query_selector_all('[aria-label="Display all matches of this league!"]')
        for button in show_buttons:
            try:
                await button.click()
                await asyncio.sleep(0.2)
            except:
                pass
                
    except Exception as e:
        print(f"   ⚠️ Ligalarni ochishda xatolik: {e}")

async def get_h2h_data(page):
    """H2H sahifasidagi barcha natijalarni yig'adi (faqat hisoblar)"""
    h2h_data = []
    
    try:
        # "Head-to-head matches" sarlavhasini topish
        h2h_header = await page.query_selector('span[data-testid="wcl-scores-overline-02"]:has-text("Head-to-head matches")')
        
        if not h2h_header:
            print("   ⚠️ 'Head-to-head matches' bo'limi topilmadi")
            return h2h_data
        
        # Sarlavhaning ota-onasidan .rows classni topish
        parent_section = await h2h_header.query_selector('xpath=ancestor::div[contains(@class, "h2h__section")]')
        
        if not parent_section:
            rows_container = await page.query_selector('.h2h__section .rows')
        else:
            rows_container = await parent_section.query_selector('.rows')
        
        if not rows_container:
            print("   ⚠️ '.rows' konteyneri topilmadi")
            return h2h_data
        
        # "Show more matches" tugmasini bosish
        try:
            show_more = await parent_section.query_selector('button.wclButtonLink--h2h')
            if show_more:
                await show_more.click()
                await asyncio.sleep(1)
                rows_container = await parent_section.query_selector('.rows')
        except:
            pass
        
        # Faqat hisoblarni olish
        rows = await rows_container.query_selector_all('.h2h__row')
        
        print(f"   📊 Topilgan H2H o'yinlar soni: {len(rows)}")
        
        for row in rows:
            try:
                # Faqat hisobni olish
                result_elems = await row.query_selector_all('.h2h__result span')
                if len(result_elems) >= 2:
                    home_score = await result_elems[0].inner_text()
                    away_score = await result_elems[1].inner_text()
                    score = f"{home_score}-{away_score}"
                    
                    h2h_data.append({
                        'score': score
                    })
                
            except Exception as e:
                continue
        
    except Exception as e:
        print(f"   H2H ma'lumotlarini olishda xatolik: {e}")
    
    return h2h_data

async def go_back_to_main(page, main_url):
    """Asosiy sahifaga qaytish"""
    try:
        await page.goto(main_url, wait_until="domcontentloaded")
        await asyncio.sleep(1.5)
        return True
    except Exception as e:
        print(f"   ⚠️ Qaytishda xatolik: {e}")
        return False

async def main():
    print("🚀 Skript boshlandi...")
    print(f"📁 Natijalar '{OUTPUT_FILE}' faylida saqlanadi.\n")
    
    # Oldingi natijalarni tozalash
    if os.path.exists(OUTPUT_FILE):
        os.remove(OUTPUT_FILE)
    
    async with async_playwright() as p:
        # Brauzerni ishga tushirish
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        main_url = "https://www.flashscore.com/"
        
        print("🌐 1/6: Flashscore.com saytiga o'tilmoqda...")
        await page.goto(main_url, wait_until="domcontentloaded")
        
        print("🍪 2/6: 'I Accept' tugmasi bosilmoqda...")
        try:
            accept_button = await page.wait_for_selector("#onetrust-accept-btn-handler", timeout=10000)
            await accept_button.click()
            print("   ✅ 'I Accept' tugmasi bosildi.")
            await asyncio.sleep(1)
        except:
            print("   ⚠️ 'I Accept' tugmasi topilmadi.")
        
        print("📂 3/6: Barcha ligalar ochilmoqda...")
        await expand_all_leagues(page)
        await asyncio.sleep(2)
        
        print("🎮 4/6: O'yinlar topilmoqda...\n")
        
        processed_count = 0
        skipped_count = 0
        error_count = 0
        
        # Barcha o'yinlarni qayta ishlash
        match_index = 0
        max_matches = 100  # Xohlagancha o'zgartiring
        
        while match_index < max_matches:
            try:
                # Har bir iteratsiyada elementlarni yangilash
                match_elements = await page.query_selector_all('.event__match')
                
                if match_index >= len(match_elements):
                    print(f"\n   📋 Barcha {len(match_elements)} ta o'yin ko'rib chiqildi.")
                    break
                
                match = match_elements[match_index]
                
                # O'yin holatini aniqlash
                stage_elem = await match.query_selector('.event__stage--block')
                stage_text = ""
                if stage_elem:
                    stage_text = await stage_elem.inner_text()
                    stage_text = stage_text.strip()
                
                # finished va live o'yinlarni o'tkazib yuborish
                if stage_text == "Finished" or (stage_text.isdigit() and int(stage_text) > 0):
                    skipped_count += 1
                    print(f"   ⏭️ O'yin #{match_index+1}: '{stage_text}' -> o'tkazib yuborildi")
                    match_index += 1
                    continue
                
                # Jamoalarning nomlarini olish
                home_team = await match.query_selector('.event__homeParticipant')
                away_team = await match.query_selector('.event__awayParticipant')
                
                home_name = await home_team.inner_text() if home_team else "?"
                away_name = await away_team.inner_text() if away_team else "?"
                match_name = f"{home_name} vs {away_name}"
                
                print(f"\n{'='*60}")
                print(f"🎯 O'yin #{processed_count + 1}: {match_name}")
                print(f"   📍 Holat: '{stage_text}'")
                
                # O'yin linkini olish
                link_elem = await match.query_selector('a.eventRowLink')
                if not link_elem:
                    print("   ⚠️ O'yin linki topilmadi")
                    match_index += 1
                    continue
                
                match_url = await link_elem.get_attribute('href')
                if not match_url:
                    print("   ⚠️ Link manzili topilmadi")
                    match_index += 1
                    continue
                
                full_url = match_url if match_url.startswith('http') else f"https://www.flashscore.com{match_url}"
                
                # O'yinni ochish
                print("   🔗 O'yin ochilmoqda...")
                await page.goto(full_url, wait_until="domcontentloaded")
                await asyncio.sleep(2)
                
                # H2H tabiga o'tish
                print("   📊 H2H qidirilmoqda...")
                h2h_found = False
                
                # Bir nechta usulda H2H tugmasini topish
                selectors = [
                    'button[data-testid="wcl-tab"]:has-text("H2H")',
                    'button:has-text("H2H")',
                    '[data-testid="wcl-tab"]:has-text("H2H")',
                    '.wcl-tab:has-text("H2H")'
                ]
                
                for selector in selectors:
                    try:
                        h2h_button = await page.wait_for_selector(selector, timeout=3000)
                        if h2h_button:
                            await h2h_button.click()
                            await asyncio.sleep(2)
                            h2h_found = True
                            print("   ✅ H2H tabi ochildi")
                            break
                    except:
                        continue
                
                if not h2h_found:
                    print("   ⚠️ H2H tugmasi topilmadi")
                    await go_back_to_main(page, main_url)
                    match_index += 1
                    continue
                
                # H2H natijalarini olish
                print("   💾 H2H natijalari olinmoqda...")
                h2h_data = await get_h2h_data(page)
                await save_h2h_results(match_name, h2h_data)
                
                # Konsolga natijalarni chiqarish
                if h2h_data:
                    print(f"   ✅ {len(h2h_data)} ta natija saqlandi:")
                    for row in h2h_data[:5]:  # Faqat birinchi 5 tasini ko'rsatish
                        print(f"      - {row['score']}")
                    if len(h2h_data) > 5:
                        print(f"      ... va yana {len(h2h_data)-5} ta")
                else:
                    print("   ⚠️ Hech qanday H2H natijasi topilmadi")
                
                # Asosiy sahifaga qaytish
                print("   🔙 Asosiy sahifaga qaytish...")
                await go_back_to_main(page, main_url)
                
                processed_count += 1
                match_index += 1
                
                # Har bir o'yindan keyin kutish
                await asyncio.sleep(1.5)
                
                # Har 5 ta o'yindan keyin qo'shimcha kutish
                if processed_count % 5 == 0:
                    print(f"\n⏳ {processed_count} ta o'yin qayta ishlandi, 3 soniya kutish...")
                    await asyncio.sleep(3)
                
            except Exception as e:
                print(f"   ❌ O'yin #{match_index+1} da xatolik: {str(e)[:100]}")
                error_count += 1
                match_index += 1
                try:
                    await go_back_to_main(page, main_url)
                except:
                    pass
                continue
        
        print(f"\n{'='*60}")
        print(f"✅ Yakunlandi!")
        print(f"   📊 Qayta ishlangan o'yinlar: {processed_count}")
        print(f"   ⏭️ O'tkazib yuborilgan o'yinlar (Finished/Live): {skipped_count}")
        print(f"   ❌ Xatoliklar: {error_count}")
        print(f"{'='*60}")
        
        print("\n✅ Brauzer ochiq qoldi.")
        print(f"📁 Natijalar '{OUTPUT_FILE}' faylida saqlandi.")
        print("\n💡 Fayl ichidagi format:")
        print("   Le Havre vs Metz")
        print("   0-0")
        print("   0-1")
        print("   1-2")
        print("   ...")
        print("\n⏳ Oynani yopish uchun 'Enter' tugmasini bosing.")
        
        await asyncio.get_event_loop().run_in_executor(None, input)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())