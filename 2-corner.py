import asyncio
import re
from datetime import datetime
from playwright.async_api import async_playwright

OUTPUT_FILE = "corner.txt"

# ----------------------------------------------------------------------
# 1. Barcha "Display all matches" tugmalarini ochish
# ----------------------------------------------------------------------
async def expand_all_display_matches(page):
    max_iterations = 30
    last_closed_count = -1
    for _ in range(max_iterations):
        buttons = await page.query_selector_all(
            'button.wcl-accordion_7Fi80[data-state="closed"][aria-label="Display all matches of this league!"]'
        )
        if not buttons:
            print("   ✅ Barcha 'Display all matches' tugmalari ochiq")
            return True
        if len(buttons) == last_closed_count:
            await page.evaluate("window.scrollBy(0, 600)")
            await asyncio.sleep(1.5)
            continue
        last_closed_count = len(buttons)
        print(f"   📂 {len(buttons)} ta yopiq tugma topildi, ochilmoqda...")
        for btn in buttons:
            try:
                await btn.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                if await btn.get_attribute("data-state") == "closed":
                    await btn.click()
                    await asyncio.sleep(0.4)
            except Exception:
                pass
        await asyncio.sleep(1)
    print("   ⚠️ Ba'zi tugmalar ochilmagan holda qoldi")
    return False

# ----------------------------------------------------------------------
# 2. Boshlanmagan o'yinlar ro'yxatini yig'ish (URL + jamolar)
# ----------------------------------------------------------------------
async def get_scheduled_matches(page):
    matches_data = []
    last_count = -1
    max_scroll = 30
    for _ in range(max_scroll):
        current = await page.query_selector_all('div.event__match.event__match--scheduled')
        if len(current) == last_count:
            await page.evaluate("window.scrollBy(0, 800)")
            await asyncio.sleep(1.5)
            new = await page.query_selector_all('div.event__match.event__match--scheduled')
            if len(new) == last_count:
                break
            else:
                last_count = len(new)
        else:
            last_count = len(current)
        await asyncio.sleep(0.5)
    final = await page.query_selector_all('div.event__match.event__match--scheduled')
    for match in final:
        try:
            link_elem = await match.query_selector('a.eventRowLink')
            if not link_elem:
                continue
            href = await link_elem.get_attribute('href')
            if not href:
                continue
            match_url = f"https://www.flashscore.com{href}" if href.startswith('/') else href
            home_elem = await match.query_selector('.event__homeParticipant .wcl-name_jjfMf')
            away_elem = await match.query_selector('.event__awayParticipant .wcl-name_jjfMf')
            home = await home_elem.inner_text() if home_elem else "?"
            away = await away_elem.inner_text() if away_elem else "?"
            matches_data.append({'url': match_url, 'home': home, 'away': away})
        except Exception:
            continue
    print(f"   📋 Jami {len(matches_data)} ta boshlanmagan o'yin topildi")
    return matches_data

# ----------------------------------------------------------------------
# 3. H2H tabini ochish (bir necha usul)
# ----------------------------------------------------------------------
async def click_h2h_tab(page):
    print("   2) H2H tugmasini bosish...")
    try:
        h2h_tab = await page.wait_for_selector('a[data-analytics-alias="h2h"]', timeout=10000)
        if h2h_tab:
            await h2h_tab.click()
            await asyncio.sleep(2)
            await page.wait_for_selector('.h2h', timeout=5000)
            print("      H2H tabi bosildi")
            return True
    except Exception as e:
        # Alternativ urinish
        try:
            h2h_tab = await page.wait_for_selector('button:has-text("H2H")', timeout=5000)
            if h2h_tab:
                await h2h_tab.click()
                await asyncio.sleep(2)
                await page.wait_for_selector('.h2h', timeout=5000)
                print("      H2H tabi bosildi")
                return True
        except Exception:
            pass
        print(f"      H2H tabi topilmadi: {e}")
    return False

# ----------------------------------------------------------------------
# 4. Head-to-head matches bo'limidan dastlabki 2 o'yin linklari
# ----------------------------------------------------------------------
async def get_head_to_head_match_links(page):
    print("   3) 'Head-to-head matches' bo'limi qidirilmoqda...")
    try:
        h2h_header = await page.wait_for_selector(
            'span[data-testid="wcl-scores-overline-02"]:has-text("Head-to-head matches")', timeout=10000
        )
        if not h2h_header:
            h2h_header = await page.query_selector('span:has-text("Head-to-head matches")')
            if not h2h_header:
                h2h_header = await page.query_selector('text="Head-to-head matches"')
        if not h2h_header:
            print("      'Head-to-head matches' sarlavhasi topilmadi")
            return []
        print("      'Head-to-head matches' sarlavhasi topildi")
        # "Show more matches" tugmasini bosish (agar mavjud bo'lsa)
        show_more = await page.query_selector('button.wclButtonLink:has-text("Show more matches")')
        if show_more:
            await show_more.click()
            await asyncio.sleep(1.5)
        # Konteynerni topish
        parent_section = await h2h_header.evaluate_handle('el => el.closest(".h2h__section.section")')
        if parent_section:
            section_elem = parent_section.as_element()
            rows_container = await section_elem.query_selector('.rows')
        else:
            rows_container = await page.query_selector('.h2h__section .rows')
        if not rows_container:
            print("      '.rows' konteyneri topilmadi")
            return []
        rows = await rows_container.query_selector_all('a.h2h__row')
        links = []
        for row in rows[:2]:
            href = await row.get_attribute('href')
            if href:
                full_url = f"https://www.flashscore.com{href}" if href.startswith('/') else href
                links.append(full_url)
        print(f"      {len(links)} ta H2H o'yini topildi")
        return links
    except Exception as e:
        print(f"      H2H o'yinlarini olishda xatolik: {e}")
        return []

# ----------------------------------------------------------------------
# 5. Corner kicks ma'lumotlarini olish (Stats tabi bosilmaydi)
# ----------------------------------------------------------------------
async def get_corner_kicks_from_page(page):
    try:
        # 1) "Show more" tugmasini bosish (bir necha usul)
        show_more_selectors = [
            'button.wclButtonLink--detailSummarySection:has-text("Show more")',
            'button[data-testid="wcl-buttonLink"]:has-text("Show more")',
            'button.wclButtonLink:has-text("Show more")'
        ]
        show_more_clicked = False
        for selector in show_more_selectors:
            try:
                show_more = await page.wait_for_selector(selector, timeout=5000)
                if show_more:
                    await show_more.click()
                    await asyncio.sleep(2)
                    print("      'Show more' tugmasi bosildi")
                    show_more_clicked = True
                    break
            except:
                continue
        if not show_more_clicked:
            print("      'Show more' tugmasi topilmadi, to'g'ridan-to'g'ri qidiriladi...")

        # 2) Sahifani pastga scroll qilish (statistika yuklanishi uchun)
        await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        await asyncio.sleep(2)

        # 3) Barcha .wcl-row_2oCpS qatorlarini skanerlash
        all_rows = await page.query_selector_all('.wcl-row_2oCpS')
        print(f"      {len(all_rows)} ta statistik qator topildi")

        for row in all_rows:
            category_elem = await row.query_selector('.wcl-category_6sT1J span')
            if category_elem:
                cat_text = await category_elem.text_content()
                if cat_text and "Corner kicks" in cat_text:
                    home_val = await row.query_selector('.wcl-homeValue_3Q-7P span')
                    away_val = await row.query_selector('.wcl-awayValue_Y-QR1 span')
                    if home_val and away_val:
                        home_txt = (await home_val.text_content()).strip()
                        away_txt = (await away_val.text_content()).strip()
                        home_num = re.findall(r'\d+', home_txt)
                        away_num = re.findall(r'\d+', away_txt)
                        result = {
                            'home': home_num[0] if home_num else home_txt,
                            'away': away_num[0] if away_num else away_txt
                        }
                        print(f"      ✅ Corner kicks topildi: {result['home']}-{result['away']}")
                        return result

        # 4) Fallback: Attack bo'limi ichida qidirish
        attack_section = await page.query_selector('div.section:has(div.sectionHeader:has-text("Attack"))')
        if attack_section:
            corner_row = await attack_section.query_selector('div.wcl-row_2oCpS:has(span:has-text("Corner kicks"))')
            if corner_row:
                home_val = await corner_row.query_selector('.wcl-homeValue_3Q-7P span')
                away_val = await corner_row.query_selector('.wcl-awayValue_Y-QR1 span')
                if home_val and away_val:
                    home_txt = (await home_val.text_content()).strip()
                    away_txt = (await away_val.text_content()).strip()
                    home_num = re.findall(r'\d+', home_txt)
                    away_num = re.findall(r'\d+', away_txt)
                    print(f"      ✅ Corner kicks topildi (Attack): {home_num[0]}-{away_num[0]}")
                    return {'home': home_num[0] if home_num else home_txt,
                            'away': away_num[0] if away_num else away_txt}

        # 5) Regex fallback
        content = await page.content()
        match = re.search(r'Corner kicks.*?(\d+).*?(\d+)', content, re.DOTALL)
        if match:
            print(f"      ✅ Corner kicks topildi (regex): {match.group(1)}-{match.group(2)}")
            return {'home': match.group(1), 'away': match.group(2)}

        print("      ⚠️ Corner kicks topilmadi")
        return None
    except Exception as e:
        print(f"      ❌ Corner kicks olishda xatolik: {e}")
        return None

# ----------------------------------------------------------------------
# 6. Bitta boshlanmagan o'yinni tahlil qilish
# ----------------------------------------------------------------------
async def analyze_match(page, match_data):
    match_url = match_data['url']
    result_corners = []

    print(f"   1) O'yin sahifasiga o'tilmoqda: {match_url}")
    try:
        await page.goto(match_url, wait_until="domcontentloaded", timeout=30000)
    except Exception as e:
        print(f"      ❌ Sahifaga o'tishda xatolik: {e}")
        return ["aniqlanmadi", "aniqlanmadi"]
    await asyncio.sleep(3)

    if not await click_h2h_tab(page):
        return ["aniqlanmadi", "aniqlanmadi"]

    h2h_links = await get_head_to_head_match_links(page)
    if len(h2h_links) < 2:
        await asyncio.sleep(2)
        h2h_links = await get_head_to_head_match_links(page)
        if len(h2h_links) < 2:
            print("   ⚠️ 2 ta H2H o'yini topilmadi")
            return ["aniqlanmadi", "aniqlanmadi"]

    for i, link in enumerate(h2h_links[:2], 1):
        print(f"\n   🔄 {i}-yakkama-yakka o'yiniga o'tilmoqda: {link}")
        try:
            await page.goto(link, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

            corner = await get_corner_kicks_from_page(page)
            if corner:
                result_corners.append(f"{corner['home']}-{corner['away']}")
            else:
                result_corners.append("aniqlanmadi")

            # Qaytish va H2H sahifasini qayta ochish
            await page.go_back()
            await asyncio.sleep(2)
            await click_h2h_tab(page)
        except Exception as e:
            print(f"      ❌ Xatolik: {str(e)[:100]}")
            result_corners.append("aniqlanmadi")

    while len(result_corners) < 2:
        result_corners.append("aniqlanmadi")
    return result_corners

# ----------------------------------------------------------------------
# 7. Asosiy sahifaga qaytish va ligalarni qayta ochish
# ----------------------------------------------------------------------
async def go_back_to_main_and_reopen(page, main_url):
    await page.goto(main_url, wait_until="domcontentloaded", timeout=30000)
    await asyncio.sleep(2)
    await expand_all_display_matches(page)

# ----------------------------------------------------------------------
# 8. Natijalarni faylga yozish (talab qilingan format)
# ----------------------------------------------------------------------
def save_to_file(filename, results):
    with open(filename, 'w', encoding='utf-8') as f:
        for idx, res in enumerate(results, 1):
            f.write(f"{idx}#{res['match']}\n\n")
            f.write(f"1-yakkama-yakka o'yinida corners: {res['corners'][0]}\n")
            f.write(f"2-yakkama-yakka o'yinida corners: {res['corners'][1]}\n\n")

# ----------------------------------------------------------------------
# 9. Asosiy ishga tushirish
# ----------------------------------------------------------------------
async def main():
    print("🚀 Dastur boshlandi...")
    print(f"📁 Natijalar '{OUTPUT_FILE}' faylida saqlanadi.\n")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        main_url = "https://www.flashscore.com/"
        print("🌐 Flashscore.com saytiga o'tilmoqda...")
        await page.goto(main_url, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(8)

        # Cookie accept
        try:
            accept_btn = await page.wait_for_selector("#onetrust-accept-btn-handler", timeout=10000)
            if accept_btn:
                await accept_btn.click()
                print("   ✅ I Accept tugmasi bosildi")
                await asyncio.sleep(1)
        except:
            print("   ⚠️ I Accept tugmasi topilmadi")

        # Football bo'limi tekshiruvi
        try:
            football_text = await page.text_content("div.menuTop__text")
            if football_text and "Football" in football_text:
                print("⚽ Football bo'limi topildi")
        except:
            print("⚠️ Football bo'limi topilmadi")

        print("\n📂 Ligalar ochilmoqda...")
        await expand_all_display_matches(page)

        print("\n🎮 Boshlanmagan o'yinlar skaner qilinmoqda...")
        matches = await get_scheduled_matches(page)

        if not matches:
            print("❌ Hech qanday boshlanmagan o'yin topilmadi!")
            await browser.close()
            return

        results = []
        processed = 0
        with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
            for idx, match_data in enumerate(matches):
                try:
                    match_name = f"{idx+1}#{match_data['home']} vs {match_data['away']}"
                    print(f"\n{'='*60}")
                    print(f"🎯 {match_name}")

                    corners = await analyze_match(page, match_data)

                    f.write(f"{match_name}\n\n")
                    f.write(f"1-yakkama-yakka o'yinida corners: {corners[0]}\n")
                    f.write(f"2-yakkama-yakka o'yinida corners: {corners[1]}\n\n")
                    f.flush()

                    results.append({'match': match_name, 'corners': corners})
                    processed += 1

                    print("\n   🔙 Asosiy sahifaga qaytish...")
                    await go_back_to_main_and_reopen(page, main_url)

                except Exception as e:
                    print(f"❌ O'yin #{idx+1} da xatolik: {str(e)[:150]}")
                    try:
                        await go_back_to_main_and_reopen(page, main_url)
                    except:
                        pass

        print(f"\n{'='*60}")
        print(f"✅ Ish yakunlandi! {processed} ta o'yin qayta ishlandi.")
        print(f"📄 Natijalar '{OUTPUT_FILE}' faylida saqlangan.")
        print("⏳ 5 soniyadan so'ng brauzer yopiladi...")
        await asyncio.sleep(5)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())