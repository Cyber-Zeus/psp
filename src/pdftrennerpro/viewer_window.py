import os
import fitz
from PySide6.QtWidgets import (QMainWindow, QLabel, QVBoxLayout, QWidget, 
                             QInputDialog, QMessageBox, QFileDialog, QListWidget, 
                             QScrollArea, QSplitter, QListWidgetItem)
from PySide6.QtGui import QPixmap, QImage, QKeyEvent, QWheelEvent, QColor
from PySide6.QtCore import Qt, QTimer

# Import der neuen Module
from pdftrennerpro.extractor import VariableExtractor
from pdftrennerpro.ui_components import UIHelpers, apply_flash_effect
from pdftrennerpro.viewer_logic import DocumentManager
from pdftrennerpro.export_engine import ExportEngine

class ViewerWindow(QMainWindow):
    def __init__(self, pdf_path, results, variables, templates):
        super().__init__()
        self.pdf_path = pdf_path
        self.results = results
        self.vars_config = variables
        self.templates = templates
        self.doc = fitz.open(pdf_path)
        
        # State & History
        self.verified_results = {}
        self.history = []
        self.zoom_factor = 1.2
        self.export_unnamed = False
        self.feedback_active = False

        # 1. Die Basis aus der Config holen (z.B. "Unbekannt")
        fallback_template = next((t for t in templates if t.name == "__FALLBACK__"), None)
        # Wir nehmen alles vor dem ersten Unterstrich als Basis-ID (z.B. "Unbekannt")
        fallback_basis = fallback_template.description.split('_')[0] if fallback_template else "Unbekannt"

        # 2. Den tatsächlichen Namen im results-Dict finden, der so anfängt
        # (Sucht nach dem Key, der z.B. "Unbekannt_ID40" heißt)
        self.fallback_name = next(
            (k for k in results.keys() if k.startswith(fallback_basis)), 
            fallback_basis
        )

        self.pending_docs = list(results.keys())

        # Standardmäßig sind alle "normal", außer Unbekannte/Fallbacks
        self.doc_states = {}
        for name in self.pending_docs:
            if name == self.fallback_name:
                self.doc_states[name] = "locked"  # Sperre setzen
            else:
                self.doc_states[name] = "active"

        self.unnamed_unlocked = False
        
            
        self.current_doc_idx = 0
        self.current_page_in_doc_idx = 0
        self.is_preview_mode = False
        self.preview_original_idx = 0
        
        self.init_ui()
        self.update_view()
        self.update_sidebar()

    def init_ui(self):
        self.setWindowTitle(f"PDF Sorter Pro - {os.path.basename(self.pdf_path)}")
        self.resize(1400, 900)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        
        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        # --- Sidebar ---
        sidebar_container = QWidget()
        sidebar_layout = QVBoxLayout(sidebar_container)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)

        UIHelpers.setup_shortcut_header(sidebar_layout)

        sidebar_layout.addWidget(QLabel("<b>Dokumente:</b>"))
        self.sidebar_list = QListWidget()
        self.sidebar_list.setFocusPolicy(Qt.FocusPolicy.NoFocus) 
        self.sidebar_list.itemDoubleClicked.connect(lambda item: self.sidebar_list.editItem(item))
        self.sidebar_list.itemChanged.connect(self.on_item_renamed)
        self.sidebar_list.itemSelectionChanged.connect(self.on_sidebar_selection_changed)
        sidebar_layout.addWidget(self.sidebar_list)
        
        UIHelpers.setup_bottom_bar(sidebar_layout, self)
        self.cb_export_unnamed.stateChanged.connect(self.toggle_export_unnamed)
        self.btn_export.clicked.connect(self.final_export)

        # --- Viewer ---
        viewer_container = QWidget()
        viewer_layout = QVBoxLayout(viewer_container)
        
        self.status_label = QLabel("Bereit")
        self.status_label.setStyleSheet("padding: 8px; font-family: monospace; font-size: 14px;")
        viewer_layout.addWidget(self.status_label)
        
        self.scroll_area = QScrollArea()
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setWidget(self.image_label)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus) 
        viewer_layout.addWidget(self.scroll_area)

        self.splitter.addWidget(sidebar_container)
        self.splitter.addWidget(viewer_container)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 7)
        
        main_layout.addWidget(self.splitter)

    # --- UI & View Updates ---
    def update_view(self):

        doc_name = ""
        # 1. Basis-Check: Haben wir überhaupt Dokumente?
        if not self.pending_docs or self.current_doc_idx == -1:
            # Falls wir im "Warten auf Y"-Zustand sind, Text bereits gesetzt, also return
            return
        elif self.current_doc_idx >= 0:
            doc_name = self.pending_docs[self.current_doc_idx]
        else:
            v_idx = abs(self.current_doc_idx) - 10
            v_keys = list(self.verified_results.keys())
            doc_name = v_keys[v_idx]

        # 2. DER TÜRSTEHER (HashMap-Check)
        # Wenn das Dokument gesperrt ist, zeigen wir das Bild nicht an
        if self.doc_states.get(doc_name) == "locked":
            self.image_label.clear()
            self.image_label.setText(
                "Dieses Dokument ist noch gesperrt.\n\n"
                "Bitte erst alle erkannten Dokumente freigeben\n"
                "oder 'Y' zum Freischalten drücken."
            )
            self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return
        
        if self.feedback_active:
            self.load_image_only() 
            return
        
        self.load_image_only()

        if self.is_preview_mode:
            mode_text, color = f"EBENE 2 (Original): Seite {self.preview_original_idx + 1} \t\t [ESC] zum Verlassen", "#FFD600"
        else:
            pages = self.results.get(doc_name) or self.verified_results.get(doc_name)
            page_count = len(pages) if pages else 0
            mode_text, color = f"EBENE 1 ({doc_name}): Blatt {self.current_page_in_doc_idx + 1}/{page_count}", "#00C853"

        self.status_label.setText(f" {mode_text} | Zoom: {int(self.zoom_factor*100)}%")
        self.status_label.setStyleSheet(f"background-color: {color}; color: black; font-weight: bold;")
    
    def load_image_only(self):
        if not self.doc: return
        try:
            if self.is_preview_mode:
                page_idx = self.preview_original_idx
            elif self.current_doc_idx < 0:
                # Verifizierte Liste: Index zurückrechnen
                # -10 wird zu 0, -11 wird zu 1...
                v_idx = abs(self.current_doc_idx) - 10
                v_keys = list(self.verified_results.keys())
                doc_name = v_keys[v_idx]
                page_idx = self.verified_results[doc_name][self.current_page_in_doc_idx]
            else:
                if not self.pending_docs or self.current_doc_idx >= len(self.pending_docs): return
                page_idx = self.results[self.pending_docs[self.current_doc_idx]][self.current_page_in_doc_idx]

            page = self.doc[page_idx]
            pix = page.get_pixmap(matrix=fitz.Matrix(self.zoom_factor, self.zoom_factor))
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
            qpixmap = QPixmap.fromImage(img)
            
            self.image_label.setPixmap(qpixmap)
            self.image_label.resize(qpixmap.size())
            apply_flash_effect(self.image_label)
        except Exception as e:
            print(f"Fehler: {e}")

    def update_sidebar(self):
        self.sidebar_list.blockSignals(True)
        self.sidebar_list.clear()
        
        # Kombinierte Liste für die Anzeige
        all_docs = self.pending_docs + list(self.verified_results.keys())
        
        for name in all_docs:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, name)
            
            # 1. Seitenanzahl ermitteln
            # Wir schauen erst in results, dann in verified_results
            pages = self.results.get(name) or self.verified_results.get(name)
            page_count = len(pages) if pages else 0
            
            # 2. Status ermitteln
            is_locked = self.doc_states.get(name) == "locked"
            has_error = "FEHLT_" in name
            is_free = name in self.verified_results
            
            # 3. Text zusammenbauen inkl. (Seitenanzahl)
            # Beispiel: ✅ Rechnung_123 (3 S.)
            status_icon = ""
            if is_free: status_icon = "✅ "
            elif is_locked: status_icon = "🔒 "
            
            error_icon = "⚠️ " if has_error else ""
            
            # Formatierung: Icon + Name + (Anzahl S.)
            display_text = f"{status_icon}{error_icon}{name} ({page_count} S.)"
            item.setText(display_text)

            # 4. Styling (wie bisher)
            if is_free:
                item.setForeground(QColor("#89eb4d"))
            elif has_error:
                item.setForeground(QColor("#ff4d4d"))
            elif is_locked:
                item.setForeground(QColor("#605E5E"))
            else:
                item.setForeground(QColor("#000000"))
            
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.sidebar_list.addItem(item)
        
        self.sidebar_list.blockSignals(False)
    

    # --- Events & Logic Glue ---
    def toggle_export_unnamed(self, state):
        self.export_unnamed = (state == 2 or state == Qt.CheckState.Checked)

    def on_sidebar_selection_changed(self):
        items = self.sidebar_list.selectedItems()
        if not items:
            return
        
        item = items[0]
        name = item.data(Qt.ItemDataRole.UserRole) # Wir nutzen die Daten-Rolle statt Text-Parsing
        self.doc_states[name] = "active"
        
        if name in self.pending_docs:
            self.current_doc_idx = self.pending_docs.index(name)
        elif name in self.verified_results:
            # Negativer Index (-1, -2, -3...)
            # Wir suchen die Position in den Keys von verified_results
            v_keys = list(self.verified_results.keys())
            idx = v_keys.index(name)
            self.current_doc_idx = -(idx + 10)

        self.current_page_in_doc_idx = 0
        self.is_preview_mode = False
        self.update_view()
        # WICHTIG: Kein update_sidebar() hier!

    def on_item_renamed(self, item):
        old_name = item.data(Qt.ItemDataRole.UserRole)
        # Den neuen Text vom UI säubern (alles vor der ersten Klammer)
        new_name = item.text().split(" ")[1]
        
        if not new_name or new_name == old_name:
            return
        
        # Sicherstellen, dass der neue Name nicht schon existiert
        if new_name in self.results or new_name in self.verified_results:
            QMessageBox.warning(self, "Fehler", "Dieser Name existiert bereits!")
            self.update_sidebar() # UI zurücksetzen
            return

        # Logik: Nur in der Liste umbenennen, in der es sich bereits befindet!
        if old_name in self.results:
            self.results[new_name] = self.results.pop(old_name)
            if old_name in self.pending_docs:
                idx = self.pending_docs.index(old_name)
                self.pending_docs[idx] = new_name
                
        elif old_name in self.verified_results:
            self.verified_results[new_name] = self.verified_results.pop(old_name)

        # WICHTIG: Die UserRole im Item aktualisieren, damit der nächste Klick funktioniert
        item.setData(Qt.ItemDataRole.UserRole, new_name)
        
        self.update_sidebar()
        self.update_view()
        self.show_feedback(f"'{old_name}' umbenannt in '{new_name}'", "yellow")

    def show_feedback(self, message, color="green"):
        color_map = {"green": "#2E7D32", "blue": "#0277BD", "red": "#C62828", "yellow": "#FBC02D"}
        selected_color = color_map.get(color.lower(), "#2E7D32")
        self.feedback_active = True
        self.status_label.setStyleSheet(f"background-color: {selected_color}; color: white; font-weight: bold; padding: 8px;")
        self.status_label.setText(f"» {message}")
        QTimer.singleShot(500, self.reset_status_after_feedback)

    def reset_status_after_feedback(self):
        self.feedback_active = False
        self.update_view()

    def undo_verify(self, doc_name):
        """Macht die Freigabe eines Dokuments rückgängig."""
        if doc_name in self.verified_results:
            DocumentManager.save_state(self)
            # Dokument zurück in die ursprünglichen Ergebnisse schieben
            self.results[doc_name] = self.verified_results.pop(doc_name)
            
            # 2. Das Dokument wieder in die Liste der ausstehenden Dokumente aufnehmen
            # Wir fügen es an der aktuellen Index-Position ein, damit der User 
            # sofort wieder bei diesem Dokument landet.
            self.current_doc_idx = 0
            self.pending_docs.insert(self.current_doc_idx, doc_name)
            self.show_feedback(f"Freigabe für {doc_name} wurde zurückgenommen.", "yellow")
            self.update_sidebar()
            self.update_view()

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom_factor += 0.1 if event.angleDelta().y() > 0 else -0.1
            self.zoom_factor = max(0.2, self.zoom_factor)
            self.update_view()
        else: super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        # --- 1. System-Shortcuts (Undo & Export) ---
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                if self.history:
                    state = self.history.pop()
                    self.results = state["results"]
                    self.verified_results = state["verified_results"]
                    self.pending_docs = state["pending_docs"]
                    self.current_doc_idx = state["current_doc_idx"]
                    self.current_page_in_doc_idx = state["current_page"]
                    self.update_sidebar()
                    self.update_view()
                    self.show_feedback("Rückgängig gemacht", "yellow")
                return
            elif event.key() == Qt.Key.Key_S:
                self.final_export()
                return

        # Name des aktuell ausgewählten Dokuments
        doc_name = ""
        if self.current_doc_idx >= 0:
            doc_name = self.pending_docs[self.current_doc_idx] if self.pending_docs else None
        elif self.current_doc_idx == -1:
           pass
        else:
            v_idx = abs(self.current_doc_idx) - 10
            v_keys = list(self.verified_results.keys())
            doc_name = v_keys[v_idx]
        # --- 2. Abort-Bedingungen ---
        if not self.pending_docs and not self.is_preview_mode:
            print("me returning right now. CASE: no pending_docs and no preview")
            return

        if self.current_doc_idx == -1 and not event.key() == Qt.Key.Key_Y:
            print("me returning right now. CASE: idx = -1 & key not y")
            return

        # --- 3. Navigation & Dokument-Manipulation ---
        
        # EBENE 1: Innerhalb des Dokuments blättern
        if event.key() == Qt.Key.Key_Right and not self.is_preview_mode:
            if not DocumentManager.navigate_page(self, "next", doc_name):
                self.show_feedback("", "red")
                return
            self.update_view()

        elif event.key() == Qt.Key.Key_Left and not self.is_preview_mode:
            if not DocumentManager.navigate_page(self, "prev", doc_name):
                self.show_feedback("", "red")
                return
            self.update_view()

        # EBENE 2: Im Original blättern (Vorschau-Modus)
        elif event.key() == Qt.Key.Key_Up:
            DocumentManager.navigate_original(self, "up")
            self.update_view()

        elif event.key() == Qt.Key.Key_Down:
            DocumentManager.navigate_original(self, "down")
            self.update_view()

        # Zoom PLUS
        elif event.key() in [Qt.Key.Key_Plus, Qt.Key.Key_Equal]:
            self.zoom_factor += 0.2
            self.update_view()
            self.show_feedback(f"Zoom: {int(self.zoom_factor * 100)}%", "blue")
            return

        # Zoom MINUS
        elif event.key() == Qt.Key.Key_Minus:
            self.zoom_factor = max(0.4, self.zoom_factor - 0.2) # Minimum 40%
            self.update_view()
            self.show_feedback(f"Zoom: {int(self.zoom_factor * 100)}%", "blue")
            return
        
        # Zoom RESET
        elif event.key() == Qt.Key.Key_0:
            self.zoom_factor = 1.2 # Dein Standardwert
            self.update_view()
            self.show_feedback("Zoom Reset", "gray")
            return

        # --- DOKUMENT FREIGEBEN (F) ---
        elif event.key() == Qt.Key.Key_F and not self.is_preview_mode:
            # Sicherheitscheck: Haben wir überhaupt ein Dokument?
            if not self.pending_docs or self.current_doc_idx < 0:
                return

            doc_name = self.pending_docs[self.current_doc_idx]

            # --- DER ENTSCHEIDENDE SCHUTZ ---
            # Wenn das aktuelle Dokument gesperrt ist, darf F absolut nichts tun!
            if self.doc_states.get(doc_name) == "locked":
                # Wir zeigen sicherheitshalber nochmal die Maske, falls sie übersprungen wurde
                self.current_doc_idx = -1
                self.image_label.clear()
                self.image_label.setText(
                    "Alle erkannten Dokumente freigegeben.\n"
                    "Zum Prüfen der nicht erkannten Dokumente 'Y' drücken.\n"
                    "Zum Exportieren STRG + S drücken."
                )
                self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.status_label.setText("Warte Antwort ab ...")
                self.update_sidebar()
                return

            # --- REGULÄRE FREIGABE-LOGIK ---
            # 1. Aktuellen Stand sichern & in verifizierte Ergebnisse verschieben
            DocumentManager.save_state(self)
            self.verified_results[doc_name] = self.results.pop(doc_name)
            self.pending_docs.pop(self.current_doc_idx)

            # 2. Prüfen: Was ist das NÄCHSTE Dokument in der Liste?
            if self.pending_docs:
                # Wir schauen, ob das neue erste Element (Index 0) gesperrt ist
                next_doc = self.pending_docs[0] 
                
                if self.doc_states.get(next_doc) == "locked":
                    # Stoppschild: Wir setzen den Index auf -1, damit kein 'doc_name' mehr gezogen wird
                    self.current_doc_idx = -1 
                    self.image_label.clear()
                    self.image_label.setText(
                        "Alle erkannten Dokumente freigegeben.\n"
                        "Zum Prüfen der nicht erkannten Dokumente 'Y' drücken.\n"
                        "Zum Exportieren STRG + S drücken."
                    )
                    self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.status_label.setText("Warte Antwort ab ...")
                    self.update_sidebar()
                    return # Sofortiger Abbruch, kein weiteres 'update_view'
            
            # 3. Index zurücksetzen für das nächste Dokument (falls nicht gesperrt)
            self.current_doc_idx = 0 if self.pending_docs else -1
            self.current_page_in_doc_idx = 0
            
            # 4. UI aktualisieren
            self.update_sidebar()
            self.update_view()
            self.show_feedback(f"'{doc_name}' freigegeben", "green")

        # --- UNBEKANNTE / GESPERRTE DOKUMENTE FREISCHALTEN (Y) ---
        elif event.key() == Qt.Key.Key_Y and not self.is_preview_mode:
            
            # 1. Alle Keys aus der HashMap finden, die aktuell noch den Status "locked" haben
            locked_keys = [k for k in self.pending_docs if self.doc_states.get(k) == "locked"]
            
            if locked_keys:
                DocumentManager.save_state(self)
                # 2. Den Status in der HashMap für all diese Keys auf "active" setzen
                for key in locked_keys:
                    self.doc_states[key] = "active"
                
                # 3. Globales Flag setzen, damit das System weiß: "Wir sind jetzt im Nacharbeits-Modus"
                self.unnamed_unlocked = True
                
                # 4. Falls der Viewer gerade auf "Neutral" (-1) steht, auf das erste Dokument springen
                if self.current_doc_idx == -1 and self.pending_docs:
                    self.current_doc_idx = 0
                    self.current_page_in_doc_idx = 0
                
                # 5. UI aktualisieren
                self.update_sidebar()
                self.update_view()
                
                # Feedback an den User
                self.show_feedback(f"{len(locked_keys)} Dokumente freigeschaltet", "blue")
                print(f"DEBUG: Folgende Gruppen wurden aktiviert: {locked_keys}")
                
            else:
                # Fallback: Falls Y gedrückt wird, aber gar nichts gesperrt war
                self.show_feedback("Keine gesperrten Dokumente vorhanden", "gray")

        # In 'Unbekannt' verschieben
        elif event.key() == Qt.Key.Key_U and doc_name and not self.is_preview_mode:
            if self.current_doc_idx < -1:
                self.undo_verify(doc_name)
            DocumentManager.move_to_unknown(self, doc_name)
            self.update_sidebar()
            self.update_view()
            self.show_feedback("Seite nach 'Unbekannt' verschoben", "blue")

        # Seite entfernen (Delete)
        elif event.key() == Qt.Key.Key_E and doc_name and not self.is_preview_mode:
            if self.current_doc_idx < -1:
                self.undo_verify(doc_name)
            DocumentManager.delete_page(self)
            self.update_sidebar()
            self.update_view()
            self.show_feedback("Seite entfernt", "red")

        # Gruppieren / Umbenennen
        elif event.key() == Qt.Key.Key_W and doc_name and not self.is_preview_mode:
            if DocumentManager.rename_or_regroup(self):
                self.update_sidebar()
                self.update_view()
                self.show_feedback("Dokument neu zugeordnet", "yellow")

        # Seite aus Original-Ebene anfügen (Hinten/Vorne)
        elif event.key() == Qt.Key.Key_H and self.is_preview_mode:
            if self.current_doc_idx < -1:
                self.undo_verify(doc_name)
            DocumentManager.attach_page(self, "after")
            self.update_sidebar()
            self.update_view()
            self.show_feedback("Seite hinten angefügt", "green")

        elif event.key() == Qt.Key.Key_V and self.is_preview_mode:
            if self.current_doc_idx < -1:
                self.undo_verify(doc_name)
            DocumentManager.attach_page(self, "before")
            self.update_sidebar()
            self.update_view()
            self.show_feedback("Seite vorne eingefügt", "green")

        # Seitenreihenfolge tauschen (Links/Rechts)
        elif event.key() == Qt.Key.Key_L and not self.is_preview_mode:
            if DocumentManager.swap_pages(self, "left", doc_name):
                self.update_view()
                self.show_feedback("Nach links verschoben", "blue")
            else:
                self.show_feedback("", "red")

        elif event.key() == Qt.Key.Key_R and not self.is_preview_mode:
            if DocumentManager.swap_pages(self, "right", doc_name):
                self.update_view()
                self.show_feedback("Nach rechts verschoben", "blue")
            else:
                self.show_feedback("", "red")

        # Vorschau-Modus verlassen
        elif event.key() == Qt.Key.Key_Escape and self.is_preview_mode:
            self.is_preview_mode = False
            self.update_view()
            self.show_feedback("Vorschau beendet", "yellow")

    def final_export(self):
        # 1. Globale Variablen validieren/abfragen (ID-Abfrage bei Bedarf)
        global_values = DocumentManager.handle_export_logic(self)
        if global_values is None: 
            return # User hat abgebrochen

        # 2. Zielordner wählen
        output_dir = QFileDialog.getExistingDirectory(self, "Export-Ordner wählen")
        if not output_dir: 
            return

        export_tasks = []
        
        # 3. Verifizierte Dokumente für den Export vorbereiten
        for doc_name, pages in self.verified_results.items():
            final_filename = doc_name
            
            # Falls im Namen noch "FEHLT_..." steht, durch globale Werte ersetzen
            for v_id, var_def in self.vars_config.items():
                placeholder = f"FEHLT_{var_def.name}"
                if placeholder in final_filename:
                    val = global_values.get(var_def.name, "UNBEKANNT")
                    final_filename = final_filename.replace(placeholder, val)
            
            export_tasks.append((final_filename, pages))

        # 4. Unbekannte / Fallback Seiten optional hinzufügen
        if self.cb_export_unnamed.isChecked():
            # Wir suchen alle Keys in results, die noch nicht verifiziert wurden
            unnamed_keys = [k for k in self.results.keys() if k == self.fallback_name]
            
            for key in unnamed_keys:
                pages = self.results[key]
                if not pages:
                    continue
                
                # Der Key selbst (z.B. Unbekannt_ID40) ist bereits aufgelöst.
                # Wir müssen nur sicherstellen, dass Platzhalter ersetzt werden, 
                # falls diese Gruppen nie manuell verifiziert (F) wurden.
                base_name = key
                for v_id, var_def in self.vars_config.items():
                    placeholder = f"FEHLT_{var_def.name}"
                    if placeholder in base_name:
                        val = global_values.get(var_def.name, "UNBEKANNT")
                        base_name = base_name.replace(placeholder, val)

                for i, p_idx in enumerate(pages):
                    # Falls mehrere Seiten in einer unbekannten Gruppe: Suffix hinzufügen
                    filename = f"{base_name}_S{i+1}" if len(pages) > 1 else base_name
                    export_tasks.append((filename, [p_idx]))

        # --- SICHERHEITS-CHECK: UNGÜLTIGE NAMEN ABFANGEN ---
        invalid_files = [name for name, _ in export_tasks if "FEHLT_" in name or "UNBEKANNT" in name]
        
        if invalid_files:
            error_msg = (
                f"Export abgebrochen!\n\n"
                f"Die folgenden {len(invalid_files)} Dateien haben keine gültige ID:\n"
                f"{', '.join(invalid_files[:3])}{'...' if len(invalid_files) > 3 else ''}\n\n"
                "Bitte benennen Sie diese Dokumente mit 'W' um oder prüfen Sie die ID-Eingabe."
            )
            QMessageBox.warning(self, "Ungültige Dateinamen", error_msg)
            return

        # 5. Export ausführen
        if export_tasks:
            engine = ExportEngine(self.pdf_path, export_tasks)
            try:
                exported = engine.run_export(output_dir)
                QMessageBox.information(self, "Erfolg", f"{len(exported)} Dateien wurden erfolgreich exportiert.")
            except Exception as e:
                QMessageBox.critical(self, "Export-Fehler", f"Fehler beim Speichern: {str(e)}")