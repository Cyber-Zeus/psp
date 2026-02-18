import json
from pdftrennerpro.models import Anchor, PageRequirement, DocumentTemplate, VariableDefinition, RecognitionConfig

class ConfigLoader:
    """Lädt die neue mapping.json Struktur in die RecognitionConfig-Modelle."""
    
    @staticmethod
    def load_config(file_path: str) -> RecognitionConfig:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            config = RecognitionConfig()

            # 1. Variablen laden (global_vars Block)
            vars_data = data.get("global_vars", {})
            for v_id, v_info in vars_data.items():
                var_def = VariableDefinition(
                    internal_id=v_id,
                    name=v_info.get("name"),
                    var_type=v_info.get("type"),
                    pattern=v_info.get("pattern"),
                    find_in_document=v_info.get("find_in_document", "")
                )
                config.variables[v_id] = var_def

            # 2. Dokumenttypen (Templates) laden
            docs_data = data.get("dokument_typen", {})
            for doc_name, doc_info in docs_data.items():
                pages = []
                for p_info in doc_info.get("seiten", []):
                    # Anker-Objekte für jede Seite erstellen
                    anchors = [
                        Anchor(
                            word=a["wort"].lower(), # Direkt normalisiert für Vergleich
                            position=tuple(a["pos"])
                        )
                        for a in p_info.get("anker", [])
                    ]
                    
                    pages.append(PageRequirement(
                        page_nr=p_info.get("seite_nr"),
                        anchors=anchors
                    ))
                
                template = DocumentTemplate(
                    name=doc_name,
                    description=doc_info.get("beschreibung", ""),
                    pages=pages
                )
                config.templates.append(template)
            
            return config

        except FileNotFoundError:
            print(f"Fehler: {file_path} nicht gefunden.")
            return RecognitionConfig()
        except json.JSONDecodeError:
            print(f"Fehler: {file_path} ist kein gültiges JSON.")
            return RecognitionConfig()
        except Exception as e:
            print(f"Unerwarteter Fehler beim Laden: {e}")
            return RecognitionConfig()