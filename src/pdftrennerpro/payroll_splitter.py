import re


class PayrollSplitter:
    # Gewichtung für die Monats-Logik
    MONTHS = {
        "januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6,
        "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12
    }

    @staticmethod
    def extract_page_data(text: str):
        """Extrahiert alle relevanten Merkmale einer einzelnen Seite."""
        # \s* erkennt nun Leerzeichen, Tabs und Zeilenumbrüche (\n)
        # (?:\d+/)* überspringt die variablen Präfixe
        id_match = re.search(r"Personal(?:-Nr\.|nummer):?[\s\n\t]*(?:\d+/)*(\d{6})", text, re.IGNORECASE)
        pers_nr = id_match.group(1) if id_match else None

        # 2. Name (Zeile nach Frau/Herr)
        # Die sicherste Variante: Sucht die Zeile direkt nach Frau/Herr
        name_match = re.search(r"(?:Frau|Herr)\s*\n\s*([A-ZÄÖÜ][^\n]+)", text)

        if name_match:
            # 1. Ganze Zeile extrahieren und säubern
            full_name = name_match.group(1).strip()
            
            # 2. In einzelne Wörter zerlegen
            parts = full_name.split()
            
            if len(parts) >= 2:
                # Den letzten Teil als Nachnamen nehmen, alles davor als Vorname(n)
                nachname = parts[-1]
                vornamen = "_".join(parts[:-1])
                name = f"{nachname}_{vornamen}"
            else:
                # Falls nur ein Wort gefunden wurde, einfach dieses nehmen
                name = full_name
        else:
            name = None

        # 3. Monate und zugehörige Jahre finden
        found_weights = []
        found_years = [] # Neue Liste für die Jahre
        lower_text = text.lower()
        
        for m_name, weight in PayrollSplitter.MONTHS.items():
            # Regex sucht: Monatsname + (Leerzeichen oder Zeilenumbruch) + 4 Ziffern
            # Beispiel: "november 2025" oder "november\n2025"
            pattern = rf"{m_name}\s+(\d{{4}})"
            match = re.search(pattern, lower_text)
            
            if match:
                found_weights.append(weight)
                found_years.append(int(match.group(1))) # Jahr als Zahl speichern
        
        # Rückgabe um das Jahr (oder die Liste der Jahre) erweitert
        return pers_nr, name, found_weights, found_years

    @staticmethod
    def get_month_name(weight: int) -> str:
        """Wandelt ein Gewicht (1-12) zurück in den Monatsnamen."""
        for name, w in PayrollSplitter.MONTHS.items():
            if w == weight:
                return name.capitalize()
        return "Unbekannt"