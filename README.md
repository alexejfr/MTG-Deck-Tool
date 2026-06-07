# MTG Deck Tool

A Python application for **Magic: The Gathering** deck management using the complete **MTGJSON AllPrintings** database.

The tool provides deck analysis, deck sorting, card name translation (German ↔ English), mana statistics, and deck comparison through a graphical user interface.

---

# Features

## Deck Analysis

* Reads deck lists from `.txt` files
* Supports English and German card names
* Automatically assumes **1 copy** if no quantity is specified
* Ignores comments (`//`) and empty lines
* Calculates:

  * Total Mana Value
  * Average Mana Value
  * Mana Curve
  * Mana Symbol distribution
  * Mana production from lands
  * Number of lands
  * Total number of cards
* Checks whether the deck contains exactly **100 cards**
* Handles Hybrid Mana correctly (`{U/B}`, `{2/U}`, etc.)
* Supports **X** mana costs by asking the user for an X value

---

## Deck Sorting

Automatically sorts decks into:

```
Commander
Planeswalkers
Creatures
Sorceries
Instants
Enchantments
Artifacts
Mana-Artifacts
Lands
Basic Lands
Other
Unknown
```

Features:

* Commander always remains at the top
* Cards inside every category are sorted alphabetically
* Category headers include the number of cards
* Deck lists include mana costs.

Example:

```text
// Creatures (31)
1 Death Baron {1}{B}{B}
1 Grave Titan {4}{B}{B}
1 Headless Rider {2}{B}
```

---

## Card Translation

Translates

* German → English
* English → English (normalization)

using the MTGJSON database.

Example

```text
Ausgewählter der Ahnfrau
```

↓

```text
Ancestor's Chosen
```

---

## Missing Card Detection

Unknown cards are reported with

* line number
* original text
* suggested card name

Example

```text
Line 42

Gravecrawier

Did you mean:

Gravecrawler
```

---

## Deck Comparison

Load two deck files simultaneously and compare

* Mana Curve
* Mana Symbols
* Mana Production
* Deck Size

---

## Supported Deck Format

With quantities

```text
1 Sol Ring
3 Island
2 Swamp
```

Without quantities

```text
Sol Ring
Island
Island
Swamp
```

Comments are ignored

```text
// Creatures

// Instants

# My Commander Deck
```

Mana costs are ignored during import

```text
1 Sol Ring {1}
1 Grave Titan {4}{B}{B}
```

---

# GUI

The graphical interface allows

* Load Deck 1
* Load Deck 2
* Analyze Deck
* Sort Deck
* Translate Deck

Results are shown directly inside the application.

---

# Requirements

Python 3.10+

Required packages

```
tkinter
json
re
unicodedata
difflib
collections
```

No additional Python packages are required.

---

# Database

The tool uses

```
AllPrintings.json
```

from

[https://mtgjson.com](https://mtgjson.com)

The JSON file must be located in the same directory as the script.

---

# Folder Structure

```
MTG/
│
├── AllPrintings.json
├── MTG_Deck_Tool.py
│
├── Wilhelt.txt
├── Temmet.txt
├── Leinore.txt
│
└── README.md
```

---

# Example Analysis Output

```
Deck Status
-----------

OK: 100 cards

Total Mana Value:
242

Average Mana Value:
3.08

Lands:
36

Mana Curve

0 : 3
1 : 9
2 : 18
3 : 20
4 : 14
5 : 8
6 : 4

Mana Symbols

W : 12
U : 31
B : 39
R : 0
G : 0
Generic : 74

Mana Production

W : 13
U : 26
B : 27
R : 0
G : 0
```
---

# Performance

The MTGJSON database is loaded **only once** during startup.

All lookups are performed using optimized hash tables, allowing instant card searches even with the complete **AllPrintings.json** database (~500 MB).

---

# License

This project is intended for personal and educational use.

Magic: The Gathering is © Wizards of the Coast LLC.

Card data is provided by **MTGJSON** under its respective license.
