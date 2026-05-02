input_file = "h2h_3000.txt"
output_file = "3000.txt"

with open(input_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

results = []
current_match = ""
scores = []

for line in lines:
    line = line.strip()

    if not line:
        continue

    # Agar yangi o'yin (vs bor)
    if "vs" in line:
        # Oldingi o'yinni tekshiramiz
        if current_match and scores:
            count = 0
            found = False

            for s in scores:
                if s == "0-0":
                    count += 1
                    if count == 3:
                        found = True
                        break
                else:
                    count = 0

            if found:
                results.append(current_match)
                results.extend(scores)
                results.append("")  # bo'sh qator

        # Yangi o'yinni boshlaymiz
        current_match = line
        scores = []

    # Agar hisob bo'lsa
    elif "-" in line:
        scores.append(line)

# Oxirgi o'yinni ham tekshiramiz
if current_match and scores:
    count = 0
    found = False

    for s in scores:
        if s == "0-0":
            count += 1
            if count == 3:
                found = True
                break
        else:
            count = 0

    if found:
        results.append(current_match)
        results.extend(scores)
        results.append("")

# Natijani yozamiz
with open(output_file, "w", encoding="utf-8") as f:
    f.write("\n".join(results))

print("Tayyor! Natijalar filtered_matches.txt ga yozildi.")