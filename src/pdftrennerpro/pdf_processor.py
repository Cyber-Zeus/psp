import subprocess
import fitz  # PyMuPDF

class PDFProcessor:
    """Verarbeitet PDFs: Führt optional OCR aus und extrahiert Text pro Seite."""

    def __init__(self, use_ocr: bool = False):
        self.use_ocr = use_ocr

    def run_ocr(self, input_path: str) -> str:
        """Ruft ocrmypdf auf und gibt den Pfad zur verarbeiteten Datei zurück."""
        output_path = input_path.replace(".pdf", "_ocr.pdf")
        
        # Aufruf von ocrmypdf (muss auf dem Linux-System installiert sein)
        # --skip-text verhindert Fehler, falls bereits Text vorhanden ist
        # -l deu setzt die Sprache auf Deutsch 
        try:
            subprocess.run([
                "ocrmypdf", "-l", "deu", "-d", "-c", "-r", "-f", "--output-type", "pdf",
                input_path, output_path
            ], check=True)
            return output_path
        except subprocess.CalledProcessError as e:
            print(f"OCR-Fehler: {e}")
            return input_path

    def get_pages_text(self, pdf_path: str) -> list:
        """Extrahiert den Text jeder einzelnen Seite."""
        doc = fitz.open(pdf_path)
        pages_content = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            pages_content.append({
                "page_index": page_num,
                "text": text
            })
            
        doc.close()
        return pages_content