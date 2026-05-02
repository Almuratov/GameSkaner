import re

input_file = "590gol.txt"
early_output = "5gol.txt"
late_output = "90gol.txt"

def extract_minutes(text):
    matches = re.findall(r"(\d+\+?\d*)'", text)
    minutes = []
    for m in matches:
        if '+' in m:
            base, extra = m.split('+')
            minutes.append(int(base) + int(extra))
        else:
            minutes.append(int(m))
    return minutes

def is_early(minutes):
    return any(0 <= m <= 5 for m in minutes)  # 0–5

def is_late(minutes):
    return any(m >= 89 for m in minutes)

with open(input_file, "r", encoding="utf-8") as f:
    content = f.read()

games = content.split("# O'yin:")

early_results = []
late_results = []

for game in games:
    if not game.strip():
        continue

    lines = game.splitlines()
    game_name = lines[0].strip()
    url = ""

    first_match = ""
    second_match = ""

    for line in lines:
        if "URL:" in line:
            url = line.replace("URL:", "").strip()
        elif "1-chi yakkama-yakka" in line:
            first_match = line
        elif "2-chi yakkama-yakka" in line:
            second_match = line

    if not first_match or not second_match:
        continue

    first_minutes = extract_minutes(first_match)
    second_minutes = extract_minutes(second_match)

    # 🔴 ERTA
    if is_early(first_minutes) and is_early(second_minutes):
        early_results.append(
            f"{game_name}\n"
            f"1-o'yin: {first_minutes}\n"
            f"2-o'yin: {second_minutes}\n"
            f"{url}\n"
            f"{'-'*40}\n"
        )

    # ⚫ KECH
    if is_late(first_minutes) and is_late(second_minutes):
        late_results.append(
            f"{game_name}\n"
            f"1-o'yin: {first_minutes}\n"
            f"2-o'yin: {second_minutes}\n"
            f"{url}\n"
            f"{'-'*40}\n"
        )

# 🔥 HEADER qo'shish
with open(early_output, "w", encoding="utf-8") as f:
    f.write(f"(🔴 0-5 minutga qadar gol) | Jami: {len(early_results)} ta\n")
    f.write("="*50 + "\n\n")
    f.writelines(early_results)

with open(late_output, "w", encoding="utf-8") as f:
    f.write(f"(⚫ 89+ minutdagi gol) | Jami: {len(late_results)} ta\n")
    f.write("="*50 + "\n\n")
    f.writelines(late_results)

print("TOP bilan natija tayyor 🚀")