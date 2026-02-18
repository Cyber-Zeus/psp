import copy
from PySide6.QtWidgets import QInputDialog, QMessageBox

class DocumentManager:
    """
    Zentrale Logik zur Manipulation der Dokumentstruktur und Navigation.
    """
    
    @staticmethod
    def save_state(window):
        """Snapshot für Undo-Historie."""
        state = {
            "results": copy.deepcopy(window.results),
            "verified_results": copy.deepcopy(window.verified_results),
            "pending_docs": list(window.pending_docs),
            "current_doc_idx": window.current_doc_idx,
            "current_page": window.current_page_in_doc_idx
        }
        window.history.append(state)
        if len(window.history) > 50: window.history.pop(0)

    @staticmethod
    def rename_or_regroup(window):
        """Logik für Taste W: Umbenennen oder Verschieben in neue/bestehende Gruppe."""
        if not window.pending_docs or window.current_doc_idx < 0: 
            return False
        
        old_name = window.pending_docs[window.current_doc_idx]
        
        # 1. Namen sammeln für den Dialog
        template_names = []
        if isinstance(window.templates, dict):
            template_names = list(window.templates.keys())
        else:
            template_names = [t.name if hasattr(t, 'name') else str(t) for t in window.templates]

        result_names = list(window.results.keys())
        all_names = sorted(list(set([n for n in (template_names + result_names) if isinstance(n, str)])))

        # Dialog anzeigen
        new_name, ok = QInputDialog.getItem(
            window, "Verschieben / Umbenennen", 
            "Zielname wählen oder neu eingeben:", 
            all_names, 
            editable=True
        )
        
        if ok and new_name:
            # Sicherheitscheck: Nicht in sich selbst verschieben
            if new_name == old_name:
                return False

            DocumentManager.save_state(window)
            
            # Seite aus altem Dokument nehmen
            page_to_move = window.results[old_name].pop(window.current_page_in_doc_idx)
            
            # In Ziel-Dokument AM ENDE hinzufügen (kein Überschreiben)
            if new_name not in window.results:
                window.results[new_name] = []
            window.results[new_name].append(page_to_move)
            
            # Falls das Ziel neu in der Arbeitsliste ist
            if new_name not in window.pending_docs and new_name not in window.verified_results:
                window.pending_docs.append(new_name)
            
            window.doc_states[new_name] = "active"

            # PRÜFUNG: Wurde das alte Dokument durch den Umzug leer?
            old_doc_is_empty = not window.results[old_name]
            
            if old_doc_is_empty:
                # Altes Dokument löschen
                window.results.pop(old_name)
                if old_name in window.pending_docs:
                    window.pending_docs.remove(old_name)
                if old_name in window.doc_states:
                    del window.doc_states[old_name]
                
                # FOKUS ÄNDERN: Springe zum Dokument, das die Seite erhalten hat
                if new_name in window.pending_docs:
                    window.current_doc_idx = window.pending_docs.index(new_name)
                    # Fokus auf die letzte Seite (die wir gerade hinzugefügt haben)
                    window.current_page_in_doc_idx = len(window.results[new_name]) - 1
            else:
                # Altes Dokument existiert noch -> Wir bleiben dort.
                # Aber wir müssen sicherstellen, dass der Seiten-Index nicht out-of-bounds läuft
                window.current_page_in_doc_idx = max(0, min(window.current_page_in_doc_idx, len(window.results[old_name]) - 1))

            return True
            
        return False

    @staticmethod
    def navigate_page(window, direction, doc_name):
        if doc_name == "":
            return False
        max_idx = 0
        if window.current_doc_idx < 0:
            max_idx = len(window.verified_results[doc_name]) - 1
        else:
            max_idx = len(window.results[doc_name]) - 1
        if direction == "next" and window.current_page_in_doc_idx < max_idx:
            window.current_page_in_doc_idx += 1
        elif direction == "prev" and window.current_page_in_doc_idx > 0:
            window.current_page_in_doc_idx -= 1
        else:
            return False
        return True

    @staticmethod
    def navigate_original(window, direction):
        if not window.is_preview_mode:
            doc_name = window.pending_docs[window.current_doc_idx]
            window.preview_original_idx = window.results[doc_name][window.current_page_in_doc_idx]
            window.is_preview_mode = True
        if direction == "up":
            window.preview_original_idx = max(0, window.preview_original_idx - 1)
        elif direction == "down":
            window.preview_original_idx = min(len(window.doc) - 1, window.preview_original_idx + 1)

    @staticmethod
    def swap_pages(window, direction, doc_name):
        if doc_name == "":
            return False
        p = []
        if window.current_doc_idx < 0:
            p = window.verified_results[doc_name]
        else:
            p = window.results[doc_name]
        i = window.current_page_in_doc_idx
        if direction == "left" and i > 0:
            DocumentManager.save_state(window)
            p[i], p[i-1] = p[i-1], p[i]
            window.current_page_in_doc_idx -= 1
            return True
        elif direction == "right" and i < len(p) - 1:
            DocumentManager.save_state(window)
            p[i], p[i+1] = p[i+1], p[i]
            window.current_page_in_doc_idx += 1
            return True
        return False

    @staticmethod
    def attach_page(window, pos):
        doc_name = window.pending_docs[window.current_doc_idx]
        DocumentManager.save_state(window)
        if pos == "after":
            window.results[doc_name].insert(window.current_page_in_doc_idx + 1, window.preview_original_idx)
            window.current_page_in_doc_idx += 1
        else:
            window.results[doc_name].insert(window.current_page_in_doc_idx, window.preview_original_idx)
        window.is_preview_mode = False

    @staticmethod
    def delete_page(window):
        doc_name = window.pending_docs[window.current_doc_idx]
        DocumentManager.save_state(window)
        window.results[doc_name].pop(window.current_page_in_doc_idx)
        if not window.results[doc_name]:
            window.results.pop(doc_name)
            window.pending_docs.remove(doc_name)
            window.current_doc_idx = 0 if window.pending_docs else -1
            window.current_page_in_doc_idx = 0
        else:
            window.current_page_in_doc_idx = max(0, window.current_page_in_doc_idx - 1)

    @staticmethod
    def move_to_unknown(window, doc_name):
        DocumentManager.save_state(window)
        p = window.results[doc_name].pop(window.current_page_in_doc_idx)
        if window.fallback_name not in window.results: window.results[window.fallback_name] = []
        window.results[window.fallback_name].append(p)
        if window.fallback_name not in window.pending_docs: window.pending_docs.append(window.fallback_name)
        if not window.results[doc_name]:
            window.results.pop(doc_name)
            window.pending_docs.remove(doc_name)
            window.current_doc_idx = 0 if window.pending_docs else -1
        window.current_page_in_doc_idx = 0

    @staticmethod
    def handle_export_logic(window):
        """
        Prüft, ob alle Dokumente freigegeben sind und ob globale Variablen 
        (wie 'kind') fehlen. Fragt diese bei Bedarf ab.
        """
        # 1. Check auf nicht freigegebene Dokumente
        
        real_pending = [name for name in window.pending_docs if name != window.fallback_name]
        
        if real_pending:
            msg = QMessageBox(window)
            msg.setWindowTitle("Offene Dokumente")
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setText(f"Es sind noch {len(real_pending)} Dokumente nicht freigegeben.")
            btn_all = msg.addButton("Alle erkannten speichern", QMessageBox.ButtonRole.ActionRole)
            btn_only_verified = msg.addButton("Nur freigegebene exportieren", QMessageBox.ButtonRole.ActionRole)
            btn_cancel = msg.addButton("Abbrechen", QMessageBox.ButtonRole.RejectRole)
            msg.exec()
            
            if msg.clickedButton() == btn_cancel: 
                return None
            
            elif msg.clickedButton() == btn_all:
                for name in list(real_pending):
                    window.verified_results[name] = window.results.pop(name)
                    if name in window.pending_docs:
                        window.pending_docs.remove(name)
            
            elif msg.clickedButton() == btn_only_verified:
                # Hier muss nichts verschoben werden. 
                # Die nachfolgende Export-Logik sollte nur auf window.verified_results zugreifen.
                pass

        # 2. Globale Variablen validieren
        global_values = {}
        for v_id, var_def in window.vars_config.items():
            if var_def.var_type == "global":
                # Wir prüfen, ob der Fehler-Platzhalter in IRGENDEINEM verifizierten Dokumentnamen steckt
                needs_manual_input = any(f"FEHLT_{var_def.name}" in name for name in window.verified_results.keys())
                
                # ODER: Falls wir die Variable gar nicht im Namen haben, aber sie trotzdem für 
                # "Unbekannte Seiten" (Suffix) brauchen könnten
                found_val = None
                
                # Wir versuchen trotzdem kurz, sie aus dem Cache zu lesen, falls sie 
                # im AnalysisThread doch gefunden wurde (optional, zur Sicherheit)
                # Aber primär schauen wir, ob wir fragen MÜSSEN:
                if needs_manual_input:
                    val, ok = QInputDialog.getText(
                        window, "ID fehlt", 
                        f"Die Variable '{var_def.name}' konnte nicht automatisch erkannt werden.\n"
                        f"Bitte manuell eingeben (z.B. 40):"
                    )
                    if not ok: return None
                    found_val = val
                else:
                    # Wenn kein "FEHLT_..." im Namen steht, wurde sie bereits erfolgreich ersetzt.
                    # Wir versuchen den Wert aus dem ersten Namen zu extrahieren, der das Pattern erfüllt
                    # (Damit die 'Unbekannt'-Logik im Export den Wert auch kennt)
                    import re
                    for name in window.verified_results.keys():
                        # Sucht nach dem Wert, der nach dem Namen der Variable im String steht (z.B. ID40 -> 40)
                        # Das ist ein simpler Fallback:
                        match = re.search(f"{var_def.name}(\\w+)", name)
                        if match:
                            found_val = match.group(1)
                            break

                global_values[var_def.name] = found_val or ""

        return global_values