import fitz  # PyMuPDF
import tkinter as tk
from tkinter import filedialog

def extract_pdf_text():
    # 1. Unsichtbares Hauptfenster erstellen (verhindert leeres Tkinter-Fenster)
    root = tk.Tk()
    root.withdraw()

    # 2. Dateidialog öffnen
    file_path = filedialog.askopenfilename(
        title="PDF Datei auswählen",
        filetypes=[("PDF Dateien", "*.pdf")]
    )

    if not file_path:
        print("Keine Datei ausgewählt.")
        return

    try:
        # 3. PDF öffnen
        doc = fitz.open(file_path)
        full_text = ""

        # 4. Text seitenweise extrahieren
        for page_num in range(len(doc)):
            page = doc[page_num]
            full_text += f"\n--- Seite {page_num + 1} ---\n"
            full_text += page.get_text()

        doc.close()

        # 5. In Konsole ausgeben
        print(full_text)
        print("\n--- Extraktion abgeschlossen ---")

    except Exception as e:
        print(f"Fehler beim Lesen der PDF: {e}")

if __name__ == "__main__":
    extract_pdf_text()