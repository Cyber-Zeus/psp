import os
import fitz

class ExportEngine:
    def __init__(self, doc_path, export_tasks):
        self.doc_path = doc_path
        self.export_tasks = export_tasks # Liste von (filename, pages_list)

    def run_export(self, output_dir):
        doc = fitz.open(self.doc_path)
        exported_files = []

        for filename, pages in self.export_tasks:
            if not filename.lower().endswith(".pdf"):
                filename += ".pdf"
            
            # Ungültige Zeichen für Dateisystem entfernen
            clean_filename = "".join(c for c in filename if c.isalnum() or c in (' ', '.', '_', '-')).strip()
            filepath = os.path.join(output_dir, clean_filename)
            
            new_pdf = fitz.open()
            for p_num in sorted(pages):
                new_pdf.insert_pdf(doc, from_page=p_num, to_page=p_num)
            
            new_pdf.save(filepath)
            new_pdf.close()
            exported_files.append(clean_filename)
            
        doc.close()
        return exported_files