import re

class VariableExtractor:
    """
    Klasse zur Extraktion von Variablen aus Text mithilfe von regulären Ausdrücken.
    """
    @staticmethod
    def extract(text: str, pattern: str) -> str:
        """
        Sucht nach einem Muster im Text und gibt den Treffer zurück.
        
        - Berücksichtigt Groß-/Kleinschreibung nicht (IGNORECASE).
        - Sucht über mehrere Zeilen hinweg (MULTILINE).
        - Gibt bei Gruppen (Klammern im Regex) die erste Gruppe zurück.
        - Gibt ansonsten den vollständigen Treffer zurück.
        - Nimmt bei mehreren Treffern das letzte Vorkommen im Dokument.
        """
        if not text or not pattern: 
            return ""
        
        # Finditer gibt Match-Objekte für alle Vorkommen zurück
        matches = list(re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE))
        
        if matches:
            # Wir nehmen das letzte Match im Dokument (z.B. für Unterschriftsdatum)
            last_match = matches[-1]
            
            # Wenn Klammern im Regex definiert sind (z.B. ID: (\d+)), extrahiere Gruppe 1
            if last_match.lastindex is not None and last_match.lastindex >= 1:
                return last_match.group(1).strip()
            else:
                # Ansonsten nimm den kompletten Treffer
                return last_match.group(0).strip()
                
        return ""