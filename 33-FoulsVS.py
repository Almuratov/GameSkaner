import re

input_file = "Fouls.txt"
output_file = "foulsDurang.txt"

with open(input_file, "r", encoding="utf-8") as f:
    content = f.read()

# O'yin bloklarini ajratish
blocks = re.findall(
    r"(=+\nO'yin: .*?\nURL: .*?\nVaqt: .*?\n=+\n.*?=+\n)",
    content,
    re.DOTALL
)

result = []

for block in blocks:
    h2h1 = re.search(r"H2H #1:\s*(\d+)\s*-\s*(\d+)", block)
    h2h2 = re.search(r"H2H #2:\s*(\d+)\s*-\s*(\d+)", block)

    # Faqat ikkalasi ham durang bo‘lsa
    if h2h1 and h2h2:
        if h2h1.group(1) == h2h1.group(2) and h2h2.group(1) == h2h2.group(2):
            result.append(block)

# Faylga yozish
with open(output_file, "w", encoding="utf-8") as f:
    f.write("".join(result))

print("✅ Faqat H2H #1 VA H2H #2 durang bo‘lgan o‘yinlar saqlandi.")