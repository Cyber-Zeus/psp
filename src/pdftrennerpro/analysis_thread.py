import fitz
from PySide6.QtCore import QThread, Signal
from pdftrennerpro.payroll_splitter import PayrollSplitter 
from pdftrennerpro.search_engine import SearchEngine
from pdftrennerpro.pdf_processor import PDFProcessor

class AnalysisThread(QThread):
    progress_signal = Signal(int)
    finished_signal = Signal(dict)
    error_signal = Signal(str)

    def __init__(self, file_path, use_ocr, recognition_config, use_payroll=False):
        super().__init__()
        self.file_path = file_path
        self.use_ocr = use_ocr
        self.config = recognition_config
        self.use_payroll = use_payroll
        
        # Initialisierung der Helfer-Klassen
        self.engine = SearchEngine()
        self.processor = PDFProcessor(use_ocr=use_ocr)

    def run(self):
        try:
            from pdftrennerpro.extractor import VariableExtractor  # Sicherstellen, dass der Extractor verfügbar ist

            # --- PHASE 1: VORVERARBEITUNG (OCR) ---
            working_path = self.file_path
            if not self.use_payroll and self.use_ocr:
                self.progress_signal.emit(0)
                working_path = self.processor.run_ocr(self.file_path)

            # --- PHASE 2: ANALYSE & GRUPPIERUNG ---
            doc = fitz.open(working_path)
            raw_results = {}
            payroll_groups = {}

            # Suche das Fallback-Template in der Config (Name: "__FALLBACK__")
            fallback_template = next((t for t in self.config.templates if t.name == "__FALLBACK__"), None)
            # Wenn kein Fallback-Template existiert, nutzen wir "Unbekannt" als Standard
            fallback_name = fallback_template.description if fallback_template and fallback_template.description else "Unbekannt"

            for i in range(len(doc)):
                page = doc[i]
                page_text = page.get_text()

                if self.use_payroll:
                    # Spezial-Logik für Lohnabrechnungen (Personal-Nummern etc.)
                    p_id, p_name, p_weights, p_years = PayrollSplitter.extract_page_data(page_text)
                    if p_id:
                        if p_id not in payroll_groups:
                            payroll_groups[p_id] = {"name": "Unbekannt", "pages": [], "weights": [], "years":[]}
                        payroll_groups[p_id]["pages"].append(i)
                        payroll_groups[p_id]["weights"].extend(p_weights)
                        payroll_groups[p_id]["years"].extend(p_years)
                        if p_name: payroll_groups[p_id]["name"] = p_name
                    else:
                        if "Unbekannt" not in raw_results: raw_results["Unbekannt"] = []
                        raw_results["Unbekannt"].append(i)
                else:
                    # Standard-Logik via SearchEngine (Anker-Wörter)
                    match_template, _ = self.engine.find_document_match(page, self.config.templates)
                    
                    if match_template and match_template.name != "__FALLBACK__":
                        final_key = match_template.name
                    else:
                        # Hier greift die neue Regel: Unbekannte Seiten bekommen den Fallback-Namen
                        final_key = fallback_name
                    
                    if final_key not in raw_results:
                        raw_results[final_key] = []
                    raw_results[final_key].append(i)

                self.progress_signal.emit(int(((i + 1) / len(doc)) * 100))

            # --- PHASE 3: PAYROLL FINALISIERUNG ---
            if self.use_payroll:
                for p_id, data in payroll_groups.items():
                    month_str = max(data["weights"]) if data["weights"] else 0
                    #max_w = max(data["weights"]) if data["weights"] else 0
                    #month_str = PayrollSplitter.get_month_name(max_w)
                    year_int = max(data["years"]) if data["years"] else 0
                    # Lohnabrechnungen haben eine eigene Namenskonvention OHNE Platzhalter
                    name = f"{year_int}-{month_str}_Abrechnung_{data['name']}"
                    raw_results[name] = sorted(data["pages"])

            # --- PHASE 4: NAMENSAUFLÖSUNG (Platzhalter ersetzen) ---
            final_resolved_results = {}
            global_vars_cache = {}

            # 1. Globale Variablen (z.B. IDkind) vorab extrahieren
            for v_id, var_def in self.config.variables.items():
                if var_def.var_type == "global":
                    target_doc_name = var_def.find_in_document
                    if target_doc_name in raw_results:
                        ref_text = " ".join([doc[p].get_text().strip() for p in raw_results[target_doc_name]])
                        found_val = VariableExtractor.extract(ref_text, var_def.pattern)
                        if found_val:
                            global_vars_cache[var_def.name] = found_val

            # 2. Alle Dokumentennamen (auch Fallbacks) bereinigen
            for original_name, pages in raw_results.items():
                # "Echte" Unbekannte ohne Fallback-Regel überspringen
                if original_name == "Unbekannt":
                    final_resolved_results[original_name] = pages
                    continue

                new_name = original_name
                # Text dieses Stapels für lokale Variablen (z.B. DATE)
                doc_text = " ".join([doc[p].get_text().strip() for p in pages])

                for v_id, var_def in self.config.variables.items():
                    if var_def.name in new_name:
                        if var_def.var_type == "global":
                            val = global_vars_cache.get(var_def.name, f"FEHLT_{var_def.name}")
                        else:
                            # Lokale Suche nach dem optimierten Pattern (z.B. Datum)
                            val = VariableExtractor.extract(doc_text, var_def.pattern) or f"FEHLT_{var_def.name}"
                        
                        new_name = new_name.replace(var_def.name, val)
                
                final_resolved_results[new_name] = pages

            doc.close()
            # Fertiges Dictionary an den Viewer übergeben
            self.finished_signal.emit(final_resolved_results)

        except Exception as e:
            self.error_signal.emit(str(e))