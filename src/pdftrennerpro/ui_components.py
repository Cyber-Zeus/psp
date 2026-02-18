from PySide6.QtWidgets import (QLabel, QVBoxLayout, QWidget, QFrame, 
                             QPushButton, QCheckBox, QGraphicsOpacityEffect)
from PySide6.QtCore import Qt, QTimer

class UIHelpers:
    """
    Kapselt die Erstellung von UI-Komponenten und visuellen Effekten für den PDF-Sorter.
    """
    
    @staticmethod
    def setup_shortcut_header(parent_layout: QVBoxLayout):
        """Erstellt die Info-Box mit Shortcuts und Farbhervorhebungen."""
        header_frame = QFrame()
        header_frame.setObjectName("HeaderFrame")
        header_frame.setStyleSheet("""
            #HeaderFrame {
                background-color: #ffffff;
                border: 2px solid #d1d1d1;
                border-radius: 8px;
            }
        """)
        header_layout = QVBoxLayout(header_frame)
        
        # Farben für die Shortcuts
        gelb = "color: #D4A017; font-weight: bold;" 
        gruen = "color: #2E7D32; font-weight: bold;"
        
        shortcut_text = (
            "<div style='font-size: 15px; line-height: 100%;'>"
            "<b style='font-size: 18px;'>Bedienung:</b><br><br>"
            f"<span style='{gelb}'>↑ / ↓</span> : Original PDF blättern (Ebene 2)<br>"
            f"<span style='{gruen}'>← / →</span> : Im Dokument blättern (Ebene 1)<br>"
            "<b>STRG + +/-</b> : Zoom +/-<br>"
            "<b>STRG + Mausrad</b> : Zoom +/-<br>"
            "<b>0</b> : Zoom zurücksetzen<br>" 
            "<b>F</b> : Dokument zum Export freigeben<br>"
            "<b>W</b> : Seite Dokument zuWeisen<br>"
            "<b>U</b> : Zu 'Unbekannt' verschieben<br>"
            "<b>E</b> : Seite vollständig Entfernen<br>"
            "<b>H / V</b>: Seite Hinten/Vorne anfügen (nur aus Ebene 2)<br>"
            "<b>L / R</b>: Seiten-Reihenfolge tauschen<br>"
            f"<span style='{gelb}'>ESC</span> : Zurück zur Ebene 1<br><br>"
            "<b>Strg + S</b> : Export starten"
            "</div>"
        )
        
        lbl = QLabel(shortcut_text)
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setWordWrap(True)
        header_layout.addWidget(lbl)
        parent_layout.addWidget(header_frame)
        parent_layout.addSpacing(10)

    @staticmethod
    def setup_bottom_bar(parent_layout: QVBoxLayout, window_instance):
        """Erstellt die Export-Optionen im unteren Bereich der Sidebar."""
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 10, 0, 0)

        window_instance.cb_export_unnamed = QCheckBox("Unbekannte Seiten exportieren")
        window_instance.cb_export_unnamed.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        window_instance.btn_export = QPushButton("Exportieren (Strg+S)")
        window_instance.btn_export.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        window_instance.btn_export.setStyleSheet("""
            QPushButton {
                background-color: #2E7D32; 
                color: white; 
                height: 40px; 
                font-weight: bold; 
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #388E3C; }
        """)

        bottom_layout.addWidget(window_instance.cb_export_unnamed)
        bottom_layout.addWidget(window_instance.btn_export)
        parent_layout.addWidget(bottom_widget)

def apply_flash_effect(label: QLabel):
    """Führt einen kurzen visuellen Flash-Effekt auf dem Label aus."""
    # Effekt initialisieren falls nicht vorhanden
    if not hasattr(label, 'flash_effect'):
        label.flash_effect = QGraphicsOpacityEffect(label)
        label.setGraphicsEffect(label.flash_effect)

    label.flash_effect.setOpacity(0.6)
    QTimer.singleShot(50, lambda: label.flash_effect.setOpacity(1.0))