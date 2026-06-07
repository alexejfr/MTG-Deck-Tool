import json
import re
import unicodedata
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from collections import defaultdict
import difflib

# -----------------------------
# NORMALIZE
# -----------------------------
def normalize(text):
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


# -----------------------------
# LOAD CARD DATA (OPTIMIZED)
# -----------------------------
def load_card_data():
    with open("AllPrintings.json", "r") as f:
        data = json.load(f)

    lookup = {}
    all_names = []

    for set_data in data.get("data", {}).values():
        if "cards" not in set_data:
            continue

        for card in set_data["cards"]:
            entry = {
                "name": card.get("name", ""),
                "manaCost": card.get("manaCost", ""),
                "manaValue": card.get("manaValue", 0),
                "types": card.get("types", []),
                "supertypes": card.get("supertypes", []),
                "text": card.get("text", ""),
                "subtypes": card.get("subtypes", [])
            }

            # English
            key_en = normalize(entry["name"])
            lookup[key_en] = entry
            all_names.append(entry["name"])

            # German
            for fdata in card.get("foreignData", []):
                if fdata.get("language") == "German":
                    key_de = normalize(fdata["name"])
                    lookup[key_de] = entry

    return lookup, all_names


card_lookup, all_card_names = load_card_data()


# -----------------------------
# PARSE DECK
# -----------------------------
def parse_deck(file_path):
    deck = []

    with open(file_path, "r") as file:
        for line_number, line in enumerate(file, 1):
            line = line.strip()

            # Mana safe handling
            line = re.sub(r"\s+(\{[^}]+\})+$", "", line)

            if not line or line.startswith("//") or line.startswith("#"):
                continue

            # Split cards safe handling
            if " // " in line:
                left, right = line.split(" // ", 1)
                if not (right and right[0].isupper()):
                    line = left.strip()

            match = re.match(r"(\d+)\s+(.+)", line)

            if match:
                count = int(match.group(1))
                name = match.group(2)
            else:
                count = 1
                name = line

            deck.append({
                "count": count,
                "name": name,
                "key": normalize(name),
                "line": line_number
            })

    return deck


# -----------------------------
# MANA PROCESSING
# -----------------------------
def process_mana_cost(mana_cost, colors, count, x_value):
    symbols = re.findall(r"\{(.*?)\}", mana_cost)

    for sym in symbols:
        if sym == "X":
            colors["generic"] += x_value * count

        elif "/" in sym:
            for part in sym.split("/"):
                if part in "WUBRG":
                    colors[part] += count
                elif part.isdigit():
                    colors["generic"] += int(part) * count

        elif sym in "WUBRG":
            colors[sym] += count

        elif sym.isdigit():
            colors["generic"] += int(sym) * count

# -----------------------------
# LAND MANA PRODUCTION
# -----------------------------
def process_land_production(card_data, mana_sources, count):
    text = card_data.get("text", "")

    # "{T}: Add {U} or {B}."
    matches = re.findall(r"Add\s+([^{]*)(\{.*?\})", text)

    symbols = re.findall(r"\{(W|U|B|R|G)\}", text)

    for sym in symbols:
        mana_sources[sym] += count

    # Spezial case
    name = card_data.get("name", "").lower()

    # Command Tower
    if "mana of any color" in text.lower():
        for c in "WUBRG":
            mana_sources[c] += count

    # Basic Land Types
    if "Plains" in card_data.get("subtypes", []):
        mana_sources["W"] += count

    if "Island" in card_data.get("subtypes", []):
        mana_sources["U"] += count

    if "Swamp" in card_data.get("subtypes", []):
        mana_sources["B"] += count

    if "Mountain" in card_data.get("subtypes", []):
        mana_sources["R"] += count

    if "Forest" in card_data.get("subtypes", []):
        mana_sources["G"] += count


# -----------------------------
# ANALYZE
# -----------------------------
def analyze(deck):
    total_cards = 0
    total_mv = 0
    non_land_cards = 0

    curve = defaultdict(int)
    colors = defaultdict(int)
    mana_sources = defaultdict(int)
    missing = []

    # Check if X exists
    contains_x = any("X" in card_lookup.get(c["key"], {}).get("manaCost", "") for c in deck)

    x_value = 0
    if contains_x:
        x_value = simpledialog.askinteger("X Value", "Enter value for X:", initialvalue=3)

    for card in deck:
        total_cards += card["count"]

        if card["key"] not in card_lookup:
            suggestion = difflib.get_close_matches(card["name"], all_card_names, n=1)
            missing.append((card["line"], card["name"], suggestion))
            continue

        data = card_lookup[card["key"]]

        if "Land" in data["types"]:
            process_land_production(data, mana_sources, card["count"])
            continue

        mv = data["manaValue"]
        total_mv += mv * card["count"]
        non_land_cards += card["count"]
        curve[int(mv)] += card["count"]

        process_mana_cost(data["manaCost"], colors, card["count"], x_value)

    avg_mv = total_mv / non_land_cards if non_land_cards else 0

    # Deck size check
    if total_cards == 100:
        deck_status = "OK: 100 cards"
    else:
        deck_status = f"WARNING: {total_cards}/100 cards"
    total_lands = total_cards - non_land_cards
    # Output
    result = f"{deck_status}\nLands: {total_lands}\n\n"
    result += f"Total MV: {total_mv}\nAverage MV: {avg_mv:.2f}\n\n"

    result += "Mana Curve:\n"
    for k in sorted(curve):
        result += f"{k}: {curve[k]}\n"

    result += "\nMana Symbols:\n"
    for c in ["W", "U", "B", "R", "G", "generic"]:
        result += f"{c}: {colors[c]}\n"

    result += "\nMana Production:\n"

    for c in ["W", "U", "B", "R", "G"]:
        result += f"{c}: {mana_sources[c]}\n"

    if missing:
        result += "\nMissing Cards:\n"
        for line, name, suggestion in missing:
            sug = suggestion[0] if suggestion else "No suggestion"
            result += f"Line {line}: {name} -> {sug}\n"

    return result, curve


# -----------------------------
# CATEGORIZE
# -----------------------------
def categorize(card, commander_name):
    if card["name"] == commander_name:
        return "Commander"

    if card["key"] not in card_lookup:
        return "Unknown"

    data = card_lookup[card["key"]]

    if "Basic" in data["supertypes"]:
        return "Basic Lands"
    if "Land" in data["types"]:
        return "Lands"
    if "Planeswalker" in data["types"]:
        return "Planeswalker"
    if "Creature" in data["types"]:
        return "Creatures"
    if "Sorcery" in data["types"]:
        return "Sorceries"
    if "Instant" in data["types"]:
        return "Instants"
    if "Enchantment" in data["types"]:
        return "Enchantments"
    if "Artifact" in data["types"]:
        if "Add" in data["text"]:
            return "Mana-Artifacts"
        return "Artifacts"

    return "Other"


# -----------------------------
# SORT
# -----------------------------
def sort_deck(deck):
    card_types = defaultdict(list)
    commander = deck[0]["name"]

    for card in deck:
        category = categorize(card, commander)
        card_types[category].append(card)

    order = [
        "Commander", "Planeswalker", "Creatures", "Sorceries",
        "Instants", "Enchantments", "Artifacts", "Mana-Artifacts",
        "Lands", "Basic Lands", "Other", "Unknown"
    ]

    output = ""

    for category in order:
        if category in card_types:
            cards_in_category = card_types[category]

            # Anzahl Karten (inkl. mehrfacher Karten)
            total_count = sum(c["count"] for c in cards_in_category)

            output += f"\n// {category} ({total_count})\n"

            sorted_cards = sorted(cards_in_category, key=lambda x: x["name"].lower())

            for c in sorted_cards:
                mana_cost = ""

                if c["key"] in card_lookup:
                    mana_cost = card_lookup[c["key"]]["manaCost"]

                if mana_cost:
                    output += f"{c['count']} {c['name']} {mana_cost}\n"
                else:
                    output += f"{c['count']} {c['name']}\n"

    return output


# -----------------------------
# TRANSLATE
# -----------------------------
def translate(deck):
    output = ""
    for c in deck:
        if c["key"] in card_lookup:
            name = card_lookup[c["key"]]["name"]
        else:
            name = c["name"]

        mana_cost = ""

        if c["key"] in card_lookup:
            mana_cost = card_lookup[c["key"]]["manaCost"]

        if mana_cost:
            output += f"{c['count']} {name} {mana_cost}\n"
        else:
            output += f"{c['count']} {name}\n"

    return output


# -----------------------------
# GUI
# -----------------------------
class MTGTool:
    def __init__(self, root):
        self.root = root
        self.root.title("MTG Deck Tool")

        self.file1 = None
        self.file2 = None

        tk.Button(root, text="Load Deck 1", command=self.load_file1).pack()
        tk.Button(root, text="Load Deck 2 (Compare)", command=self.load_file2).pack()

        tk.Button(root, text="Analyze", command=self.run_analysis).pack()
        tk.Button(root, text="Sort", command=self.run_sort).pack()
        tk.Button(root, text="Translate", command=self.run_translate).pack()

        self.text = tk.Text(root, width=120, height=40)
        self.text.pack()

    def load_file1(self):
        self.file1 = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        messagebox.showinfo("Loaded", f"Deck 1:\n{self.file1}")

    def load_file2(self):
        self.file2 = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        messagebox.showinfo("Loaded", f"Deck 2:\n{self.file2}")

    def run_analysis(self):
        if not self.file1:
            return

        deck1 = parse_deck(self.file1)
        result, _ = analyze(deck1)

        if self.file2:
            deck2 = parse_deck(self.file2)
            result2, _ = analyze(deck2)
            result += "\n\n--- SECOND DECK ---\n\n" + result2

        self.show(result)

    def run_sort(self):
        if not self.file1:
            return

        deck = parse_deck(self.file1)
        result = sort_deck(deck)
        self.show(result)

    def run_translate(self):
        if not self.file1:
            return

        deck = parse_deck(self.file1)
        result = translate(deck)
        self.show(result)

    def show(self, text):
        self.text.delete(1.0, tk.END)
        self.text.insert(tk.END, text)


# -----------------------------
# START
# -----------------------------
root = tk.Tk()
app = MTGTool(root)
root.mainloop()
