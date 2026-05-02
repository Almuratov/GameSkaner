import asyncio
from playwright.async_api import async_playwright
from datetime import datetime
import re
import os

OUTPUT_FILE = "590gol.txt"

async def save_goal_results(match_name, main_match_url, h2h_results, file_handle):
    """Gol natijalarini faylga yozadi"""
    file_handle.write(f"\n{'='*60}\n")
    file_handle.write(f"# O'yin: {match_name}\n")
    file_handle.write(f"URL: {main_match_url}\n")
    file_handle.write(f"Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    file_handle.write(f"{'='*60}\n")
    
    for result in h2h_results:
        if result['goals']:
            file_handle.write(f"{result['index']}-chi yakkama-yakka o'yinida: {', '.join(result['goals'])} daqiqada gol mavjud\n")
        else:
            file_handle.write(f"{result['index']}-chi yakkama-yakka o'yinida: gol topilmadi\n")
    
    file_handle.write(f"{'='*60}\n")
    file_handle.flush()

async def expand_all_leagues(page):
    """Barcha ligalarni ochish"""
    try:
        expand_buttons = await page.query_selector_all('button.wcl-accordion_7Fi80[aria-expanded="false"]')
        if expand_buttons:
            for button in expand_buttons:
                try:
                    await button.click()
                    await asyncio.sleep(0.2)
                except:
                    pass
    except Exception:
        pass

async def ensure_all_leagues_expanded(page):
    """Barcha ligalar ochiq ekanligini tekshiradi"""
    try:
        await expand_all_leagues(page)
        await asyncio.sleep(1)
        return True
    except:
        return True

async def go_back_to_main(page, main_url):
    """Asosiy sahifaga qaytish"""
    try:
        await page.goto(main_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)
        await ensure_all_leagues_expanded(page)
        return True
    except Exception as e:
        print(f"   ⚠️ Qaytishda xatolik: {str(e)[:50]}")
        return False

async def get_first_half_goals_only(page):
    """FAQAT 1st Half bo'limidagi gollarni olish (2nd Half dan emas)"""
    goals = []
    
    try:
        # 1st Half bo'limini topish
        sections = await page.query_selector_all('.smv__verticalSections.section')
        
        for section in sections:
            # Section ichida 1st Half headerini qidirish
            header = await section.query_selector('.wclHeaderSection--summary:has-text("1st Half")')
            if header:
                # 1st Half bo'limi topildi
                # Faqat shu section ichidagi gollarni olish
                incidents = await section.query_selector_all('.smv__incident')
                
                for incident in incidents:
                    try:
                        # Gol belgisini tekshirish
                        svg = await incident.query_selector('svg[data-testid="wcl-icon-incidents-goal-soccer"]')
                        if svg:
                            time_box = await incident.query_selector('.smv__timeBox')
                            if time_box:
                                time_text = await time_box.text_content()
                                time_text = time_text.strip()
                                if time_text and time_text not in goals:
                                    goals.append(time_text)
                                    print(f"         ⚽ Gol topildi: {time_text}")
                    except:
                        continue
                break  # 1st Half topildi, qolgan sectionlarni tekshirish shart emas
        
        if goals:
            print(f"         📊 1st Half da jami {len(goals)} ta gol topildi")
        else:
            print("         📊 1st Half da gol topilmadi")
        
        return goals
        
    except Exception as e:
        print(f"         ⚠️ Gollarni olishda xatolik: {str(e)[:50]}")
        return goals

async def get_h2h_matches(page):
    """Head-to-head matches bo'limidagi dastlabki 2 ta o'yinni topadi"""
    h2h_matches = []
    
    try:
        # Head-to-head matches bo'limini aniq topish
        h2h_span = await page.query_selector('span[data-testid="wcl-scores-overline-02"]:has-text("Head-to-head matches")')
        
        if not h2h_span:
            h2h_span = await page.query_selector('span:has-text("Head-to-head matches")')
        
        if not h2h_span:
            print("   ⚠️ 'Head-to-head matches' bo'limi topilmadi")
            return h2h_matches
        
        # Spanning parent section elementini topish
        h2h_section = await h2h_span.query_selector('xpath=ancestor::div[contains(@class, "h2h__section")]')
        
        if not h2h_section:
            print("   ⚠️ '.h2h__section' elementi topilmadi")
            return h2h_matches
        
        # .rows konteynerini topish
        rows_container = await h2h_section.query_selector('div.rows')
        
        if not rows_container:
            print("   ⚠️ '.rows' konteyneri topilmadi")
            return h2h_matches
        
        # Barcha o'yin linklarini olish
        rows = await rows_container.query_selector_all('a.h2h__row')
        
        # Faqat birinchi 2 ta o'yin
        rows = rows[:2]
        print(f"   📊 Topilgan H2H o'yinlar soni: {len(rows)} (faqat 2 tasi tekshiriladi)")
        
        for idx, row in enumerate(rows, 1):
            try:
                href = await row.get_attribute('href')
                if href:
                    if href.startswith('/'):
                        match_url = f"https://www.flashscore.com{href}"
                    else:
                        match_url = href
                    h2h_matches.append({'url': match_url, 'index': idx})
                    print(f"      H2H #{idx}: URL olingan")
            except Exception as e:
                print(f"      ⚠️ H2H #{idx} linkini olishda xatolik")
                continue
                
    except Exception as e:
        print(f"   H2H o'yinlarini olishda xatolik: {str(e)[:50]}")
    
    return h2h_matches

async def click_h2h_tab(page):
    """H2H tabini bosish"""
    try:
        selectors = [
            'button[data-testid="wcl-tab"]:has-text("H2H")',
            'button:has-text("H2H")'
        ]
        
        for selector in selectors:
            try:
                h2h_button = await page.wait_for_selector(selector, timeout=5000)
                if h2h_button:
                    await h2h_button.click()
                    await asyncio.sleep(2)
                    return True
            except:
                continue
        return False
    except:
        return False

async def click_summary_tab(page):
    """Summary tabiga o'tish"""
    try:
        summary_button = await page.query_selector('button[data-testid="wcl-tab"]:has-text("Summary")')
        if summary_button:
            await summary_button.click()
            await asyncio.sleep(2)
            print("         ✓ Summary tabiga o'tildi")
            return True
        return False
    except:
        return False

def is_live_or_finished(stage_text):
    """O'yinning live yoki finished holatida ekanligini tekshiradi"""
    if not stage_text:
        return False
    
    if stage_text == "Finished":
        return True
    
    live_keywords = ["live", "half time", "ht", "1st", "2nd", "et", "pen.", "break", "postp", "abandoned"]
    
    text_lower = stage_text.lower()
    for keyword in live_keywords:
        if keyword in text_lower:
            return True
    
    if re.match(r'^(\d+(\+\d+)?)$', stage_text.strip()):
        return True
    
    return False

async def safe_goto(page, url, timeout=45000):
    """Xavfsiz navigatsiya"""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=timeout)
        return True
    except Exception as e:
        print(f"      ⚠️ Navigatsiya xatoligi: {str(e)[:50]}")
        return False

async def main():
    print("🚀 Skript boshlandi...")
    print(f"📁 Natijalar '{OUTPUT_FILE}' faylida saqlanadi.\n")
    
    f = open(OUTPUT_FILE, "w", encoding="utf-8")
    f.write("=" * 80 + "\n")
    f.write("1ST HALF GOL STATISTIKASI\n")
    f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write("=" * 80 + "\n\n")
    f.flush()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        main_url = "https://www.flashscore.com/"
        
        print("🌐 Flashscore.com saytiga o'tilmoqda...")
        await safe_goto(page, main_url)
        await asyncio.sleep(2)
        
        print("🍪 'I Accept' tugmasi bosilmoqda...")
        try:
            accept_button = await page.wait_for_selector("#onetrust-accept-btn-handler", timeout=10000)
            await accept_button.click()
            print("   ✅ 'I Accept' tugmasi bosildi.")
            await asyncio.sleep(1)
        except:
            print("   ⚠️ 'I Accept' tugmasi topilmadi.")
        
        print("📂 Barcha ligalar ochilmoqda...")
        await ensure_all_leagues_expanded(page)
        await asyncio.sleep(2)
        
        processed_count = 0
        skipped_count = 0
        error_count = 0
        max_matches = 30
        match_index = 0
        
        print("🎮 O'yinlar qayta ishlanmoqda...\n")
        
        while processed_count < max_matches:
            try:
                match_elements = await page.query_selector_all('.event__match')
                total_matches = len(match_elements)
                
                if match_index >= total_matches:
                    print(f"\n   📋 Barcha {total_matches} ta o'yin ko'rib chiqildi.")
                    break
                
                match = match_elements[match_index]
                
                stage_elem = await match.query_selector('.event__stage--block')
                stage_text = ""
                if stage_elem:
                    stage_text = await stage_elem.inner_text()
                    stage_text = stage_text.strip()
                
                if is_live_or_finished(stage_text):
                    status_display = stage_text if stage_text else "Unknown"
                    if stage_text and stage_text not in ["Finished"]:
                        status_display = f"LIVE ({stage_text})"
                    
                    skipped_count += 1
                    print(f"   ⏭️ O'yin #{match_index+1}: {status_display} -> o'tkazib yuborildi")
                    match_index += 1
                    continue
                
                home_team = await match.query_selector('.event__homeParticipant')
                away_team = await match.query_selector('.event__awayParticipant')
                
                home_name = await home_team.inner_text() if home_team else "?"
                away_name = await away_team.inner_text() if away_team else "?"
                match_name = f"{home_name} vs {away_name}"
                
                print(f"\n{'='*60}")
                print(f"🎯 O'yin #{processed_count + 1}: {match_name}")
                print(f"   📍 Holat: '{stage_text}'")
                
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
                
                if match_url.startswith('/'):
                    full_url = f"https://www.flashscore.com{match_url}"
                else:
                    full_url = match_url
                
                print("   🔗 O'yin ochilmoqda...")
                if not await safe_goto(page, full_url):
                    print("   ⚠️ O'yin ochilmadi, keyingisiga o'tiladi")
                    match_index += 1
                    continue
                await asyncio.sleep(2)
                
                print("   📊 H2H qidirilmoqda...")
                h2h_found = await click_h2h_tab(page)
                
                if not h2h_found:
                    print("   ⚠️ H2H tugmasi topilmadi")
                    await go_back_to_main(page, main_url)
                    match_index += 1
                    continue
                
                print("   ✅ H2H tabi ochildi")
                await asyncio.sleep(2)
                
                print("   🔍 H2H o'yinlari qidirilmoqda...")
                h2h_matches = await get_h2h_matches(page)
                
                if not h2h_matches:
                    print("   ⚠️ H2H o'yinlari topilmadi")
                    await go_back_to_main(page, main_url)
                    match_index += 1
                    continue
                
                h2h_results = []
                
                for h2h in h2h_matches:
                    print(f"\n   🔄 H2H #{h2h['index']}/{len(h2h_matches)}")
                    
                    try:
                        if not await safe_goto(page, h2h['url']):
                            print(f"      ⚠️ H2H o'yini ochilmadi")
                            h2h_results.append({'index': h2h['index'], 'goals': []})
                            continue
                        
                        await asyncio.sleep(2)
                        
                        # Summary tabiga o'tish
                        await click_summary_tab(page)
                        
                        # Sahifani pastga aylantirish
                        await page.evaluate('window.scrollTo(0, 400)')
                        await asyncio.sleep(1)
                        
                        print(f"      📊 1st Half gollari qidirilmoqda...")
                        goals = await get_first_half_goals_only(page)
                        
                        h2h_results.append({
                            'index': h2h['index'],
                            'goals': goals
                        })
                        
                        if goals:
                            print(f"      ✅ {len(goals)} ta gol topildi: {', '.join(goals)}")
                        else:
                            print(f"      ⚠️ 1st Half da gol topilmadi")
                        
                    except Exception as e:
                        print(f"      ❌ Xatolik: {str(e)[:80]}")
                        h2h_results.append({'index': h2h['index'], 'goals': []})
                    
                    await asyncio.sleep(1)
                
                await save_goal_results(match_name, full_url, h2h_results, f)
                
                print(f"\n   ✅ Natijalar saqlandi:")
                for result in h2h_results:
                    if result['goals']:
                        print(f"      H2H #{result['index']}: {', '.join(result['goals'])} daqiqada gol")
                    else:
                        print(f"      H2H #{result['index']}: gol topilmadi")
                
                print("\n   🔙 Asosiy sahifaga qaytish...")
                if not await go_back_to_main(page, main_url):
                    print("   ⚠️ Qaytishda muammo, brauzerni qayta yuklash...")
                    await page.reload()
                    await asyncio.sleep(3)
                    await ensure_all_leagues_expanded(page)
                
                processed_count += 1
                match_index += 1
                await asyncio.sleep(1)
                
                if processed_count % 5 == 0:
                    print(f"\n⏳ {processed_count} ta o'yin qayta ishlandi, 3 soniya kutish...")
                    await asyncio.sleep(3)
                
            except Exception as e:
                print(f"   ❌ O'yin #{match_index+1} da xatolik: {str(e)[:80]}")
                error_count += 1
                match_index += 1
                try:
                    await page.reload()
                    await asyncio.sleep(3)
                    await ensure_all_leagues_expanded(page)
                except:
                    pass
                continue
        
        print(f"\n{'='*60}")
        print(f"✅ Yakunlandi!")
        print(f"   📊 Qayta ishlangan o'yinlar: {processed_count}")
        print(f"   ⏭️ O'tkazib yuborilgan o'yinlar: {skipped_count}")
        print(f"   ❌ Xatoliklar: {error_count}")
        print(f"{'='*60}")
        
        print(f"\n📁 Natijalar '{OUTPUT_FILE}' faylida saqlandi.")
        f.close()
        
        print("\n⏳ Oynani yopish uchun 'Enter' tugmasini bosing.")
        await asyncio.get_event_loop().run_in_executor(None, input)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())