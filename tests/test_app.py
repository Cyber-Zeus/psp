def test_first():
    """An initial test for the app."""
    assert 1 + 1 == 2

import re

# Test-Daten mit verschiedenen Schwierigkeitsgraden
test_cases = [
    "Frau\nAnne-Marie Meyer",
    "Herr\nLudwig van Beethoven",
    "Frau\nSabine von der Heide",
    "Herr\nKarl-Theodor zu Guttenberg",
    "Frau\nMaximilian-Friedrich von und zu Lerchenfeld\n(München)", # Mit Text in neuer Zeile
    "Frau\nBetül Düzenli",
    "Frau\nJohanna-Katharina Lorenz",

]


def extract_name(text):
    # Der Regex: Findet Frau/Herr, gefolgt von Zeilenumbruch, 
    # fängt alles ab dem ersten Großbuchstaben bis zum Zeilenende ein.
    match = re.search(r"(?:Frau|Herr)\s*\n\s*([A-ZÄÖÜ][^\n]+)", text)
    if match:
        return match.group(1).strip().replace(" ", "_")
    return "Nicht gefunden"

# Test-Loop
def test_second():
    for i, case in enumerate(test_cases, 1):
        print(f"Test {i}: {extract_name(case)}")

def test_extraction(text):
    # 1. Personalnummer (Logik: Sucht nach P-Nummer, ignoriert Präfixe, nimmt letzte 6 Stellen)
    id_match = re.search(r"Personal(?:-Nr\.|nummer):?\s*(?:\d+/)*(\d{6})", text, re.IGNORECASE)
    pers_nr = id_match.group(1) if id_match else "Nicht gefunden"

    # 2. Name (Logik: Zeile nach Frau/Herr, Umdrehen zu Nachname_Vorname)
    name_match = re.search(r"(?:Frau|Herr)\s*\n\s*([A-ZÄÖÜ][^\n]+)", text)
    if name_match:
        full_name = name_match.group(1).strip()
        parts = full_name.split()
        if len(parts) >= 2:
            # Nachname ist das letzte Wort, alles davor sind Vornamen
            name = f"{parts[-1]}_{'_'.join(parts[:-1])}"
        else:
            name = full_name
    else:
        name = "Nicht gefunden"

    return pers_nr, name

# --- TEST-SZENARIEN ---

test_cases = [
    {
        "description": "Neues Format Personalnummer + Einfacher Name",
        "text": "Personalnummer: 02916/30151/000006\nHerr\nHeinz Peterson"
    },
    {
        "description": "Altes Format Personalnummer + Mehrere Vornamen",
        "text": "Personal-Nr. 123456\nFrau\nAnne-Marie Sophie Meyer"
    },
    {
        "description": "Personalnummer mit Schrägstrich + Adelsname",
        "text": "Personalnummer: 999/888/777654\nHerr\nLudwig van Beethoven"
    },
    {
        "description": "Format ohne Doppelpunkt + Bindestrich-Name",
        "text": "Personalnummer 000111\nFrau\nMarie-Luise Schmidt-Müller"
    }
]

print(f"{'Beschreibung':<45} | {'Pers-Nr':<10} | {'Name (Umgreht)'}")
print("-" * 85)

for case in test_cases:
    p_nr, p_name = test_extraction(case["text"])
    print(f"{case['description']:<45} | {p_nr:<10} | {p_name}")

test_text = """
Personalnummer: 
02916/30151/000006
"""

# Der neue Regex
match = re.search(r"Personal(?:-Nr\.|nummer):?[\s\n\t]*(?:\d+/)*(\d{6})", test_text, re.IGNORECASE)

if match:
    print(f"Gefundene Nummer: {match.group(1)}")
else:
    print("Nicht gefunden")