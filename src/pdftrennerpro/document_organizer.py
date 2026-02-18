from typing import List, Dict
from pdftrennerpro.models import DocumentTemplate
from pdftrennerpro.search_engine import SearchEngine
from pdftrennerpro.pdf_processor import PDFProcessor

class DocumentOrganizer:
    """Koordiniert den Prozess vom Einlesen der PDF bis zur Zuordnung der Seiten."""

    def __init__(self, templates: List[DocumentTemplate], use_ocr: bool = False):
        self.templates = templates
        self.processor = PDFProcessor(use_ocr=use_ocr)
        self.engine = SearchEngine()

    def process_file(self, input_path: str) -> Dict[str, List[int]]:
        """
        Analysiert die PDF und gruppiert Seiten-Indizes nach Dokumentnamen.
        Gibt ein Dictionary zurück: {'DokumentName': [Seitenliste], 'Unbekannt': [Seitenliste]}
        """
        # 1. Optionaler OCR-Lauf
        working_path = input_path
        if self.processor.use_ocr:
            print(f"Starte OCR für {input_path}...")
            working_path = self.processor.run_ocr(input_path)

        # 2. Text extrahieren
        pages_data = self.processor.get_pages_text(working_path)
        
        # 3. Zuordnung
        results = {"Unbekannt": []}
        
        for page in pages_data:
            match = self.engine.find_document_match(page["text"], self.templates)
            
            if match:
                if match.name not in results:
                    results[match.name] = []
                results[match.name].append(page["page_index"])
            else:
                results["Unbekannt"].append(page["page_index"])
        
        return results