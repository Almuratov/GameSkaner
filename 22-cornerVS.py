import re

input_file = "Corner.txt"
output_file = "cornersDurang.txt"

with open(input_file, "r", encoding="utf-8") as f:
    content = f.read()

# Har bir o‘yinni bloklarga ajratamiz
matches = re.split(r"\n(?=\d+#)", content)

durang_games = []

for match in matches:
    # 1-yakkama natija
    first = re.search(r"1-yakkama-yakka o'yinida corners:\s*(\d+)-(\d+)", match)
    # 2-yakkama natija
    second = re.search(r"2-yakkama-yakka o'yinida corners:\s*(\d+)-(\d+)", match)

    if first and second:
        f1, f2 = int(first.group(1)), int(first.group(2))
        s1, s2 = int(second.group(1)), int(second.group(2))

        # Ikkalasi ham durang bo‘lsa
        if f1 == f2 and s1 == s2:
            durang_games.append(match.strip())

# Natijani faylga yozamiz
with open(output_file, "w", encoding="utf-8") as f:
    for game in durang_games:
        f.write(game + "\n\n")

print("Tayyor! Durang o'yinlar cornersDurang.txt ga yozildi.")