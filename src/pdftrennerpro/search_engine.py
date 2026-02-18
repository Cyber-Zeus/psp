# search_engine.py
import fitz
from typing import List, Optional, Tuple
from difflib import SequenceMatcher
from pdftrennerpro.models import DocumentTemplate, PageRequirement

class SearchEngine:
    """
    Identifiziert Dokumenttypen basierend auf Anker-Wörtern und deren 
    geometrischer Position auf der Seite.
    """

    def __init__(self, similarity_threshold: float = 0.7, zone_tolerance: float = 0.05):
        self.similarity_threshold = similarity_threshold
        self.zone_tolerance = zone_tolerance

    def get_similarity(self, a: str, b: str) -> float:
        """Berechnet die Ähnlichkeit zweier Wörter (0.0 bis 1.0)."""
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()

    def check_page_match(self, page: fitz.Page, requirement: PageRequirement) -> float:
        """
        Prüft, wie gut eine PDF-Seite zu den Anforderungen (Ankern) passt.
        Gibt einen Score zwischen 0.0 und 1.0 zurück.
        """
        if not requirement.anchors:
            return 0.0

        page_rect = page.rect
        w, h = page_rect.width, page_rect.height
        
        # Extrahiere Wörter mit Koordinaten: (x0, y0, x1, y1, "text", ...)
        words_on_page = page.get_text("words")
        
        hits = 0
        total_anchors = len(requirement.anchors)

        for anchor in requirement.anchors:
            target_word = anchor.word
            tx, ty = anchor.position # Referenz-Koordinaten aus mapping.json

            anchor_found = False
            for w_data in words_on_page:
                # Berechne relative Mitte des Wortes auf der aktuellen Seite
                curr_text = w_data[4]
                cx = (w_data[0] + w_data[2]) / 2 / w
                cy = (w_data[1] + w_data[3]) / 2 / h

                # 1. Geometrischer Check (Ist das Wort etwa an der richtigen Stelle?)
                if abs(cx - tx) < self.zone_tolerance and abs(cy - ty) < self.zone_tolerance:
                    
                    # 2. Text-Fuzzy Check (Stimmt der Inhalt?)
                    if self.get_similarity(curr_text, target_word) >= self.similarity_threshold:
                        hits += 1
                        anchor_found = True
                        break # Dieser Anker ist gefunden
            
        return hits / total_anchors

    def find_document_match(self, page: fitz.Page, templates: List[DocumentTemplate]) -> Tuple[Optional[DocumentTemplate], float]:
        """
        Vergleicht eine Seite gegen alle Templates und gibt das beste Match zurück.
        Gibt (Template, Score) zurück.
        """
        best_template = None
        best_score = 0.0

        for template in templates:
            for page_req in template.pages:
                score = self.check_page_match(page, page_req)
                
                # Wir nehmen das Match nur an, wenn der Score signifikant ist (z.B. > 50%)
                if score > best_score and score >= 0.5:
                    best_score = score
                    best_template = template

        return best_template, best_score