import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QPushButton, QVBoxLayout, 
                             QWidget, QFileDialog, QCheckBox, QProgressBar, QLabel,
                             QMessageBox, QInputDialog, QLineEdit)
from PySide6.QtCore import QSettings
from pdftrennerpro.config_loader import ConfigLoader
from pdftrennerpro.viewer_window import ViewerWindow
from pdftrennerpro.analysis_thread import AnalysisThread


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF-Trenner")
        self.resize(400, 250)
        self.password = "pawo123"

        # QSettings Initialisierung (Firma-Name, App-Name)
        self.settings = QSettings("DKPlus", "PDF-Trenner")

        # Konfiguration beim Start laden
        self.config = None
        self.selected_file = None

        # UI Setup
        self.init_ui()
        
        # Letzte Konfiguration beim Start laden
        self.load_last_config()

    def init_ui(self):
        layout = QVBoxLayout()

        # Label zur Anzeige der aktuellen Datei
        self.label_status = QLabel("Keine Mapping-Datei geladen")
        self.label_status.setWordWrap(True)
        self.label_status.setStyleSheet("color: gray; font-style: italic;")
        
        # Button zum Laden
        self.btn_load_config = QPushButton("Mapping-Datei auswählen (ADMIN!)")
        self.btn_load_config.clicked.connect(self.select_mapping_file)

        # Elemente zum Layout hinzufügen
        layout.addWidget(QLabel("<b>Aktuelle Konfiguration:</b>"))
        layout.addWidget(self.label_status)
        layout.addSpacing(10)
        layout.addWidget(self.btn_load_config)
        layout.addStretch()

        self.label = QLabel("Keine Datei ausgewählt")
        layout.addWidget(self.label)

        self.btn_select = QPushButton("PDF Datei auswählen")
        self.btn_select.clicked.connect(self.select_file)
        layout.addWidget(self.btn_select)

        self.cb_ocr = QCheckBox("Anklicken, wenn Datei SCAN ist!!!")
        self.cb_ocr.setChecked(False)
        self.cb_ocr.setEnabled(False)
        layout.addWidget(self.cb_ocr)

        self.cb_paycheck = QCheckBox("NUR für Gehaltsabrechnung")
        self.cb_paycheck.setChecked(True)
        layout.addWidget(self.cb_paycheck)

        self.btn_start = QPushButton("Analyse starten")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start_processing)
        layout.addWidget(self.btn_start)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "PDF öffnen", "", "PDF Files (*.pdf)")
        if file_path:
            self.selected_file = file_path
            self.label.setText(f"Ausgewählt: {os.path.basename(file_path)}")
            self.btn_start.setEnabled(True)

    def start_processing(self):
        if not self.selected_file:
            return
            
        self.btn_start.setEnabled(False)
        self.btn_select.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Übergabe der geladenen Config an den Thread
        self.thread = AnalysisThread(
            self.selected_file, 
            self.cb_ocr.isChecked(), 
            self.config,
            use_payroll=self.cb_paycheck.isChecked() # Übergabe an den Thread
        )
        self.thread.progress_signal.connect(self.progress_bar.setValue)
        self.thread.finished_signal.connect(self.on_finished)
        self.thread.error_signal.connect(self.on_error)
        self.thread.start()

    def on_finished(self, results):
        self.progress_bar.setVisible(False)
        self.btn_select.setEnabled(True)
        self.btn_start.setEnabled(True)
        
        # Viewer öffnen: Übergibt Ergebnisse, die Variablen-Definitionen und Templates
        self.viewer = ViewerWindow(
            self.selected_file, 
            results, 
            self.config.variables, 
            self.config.templates
        )
        self.viewer.show()

    def on_error(self, message):
        self.progress_bar.setVisible(False)
        self.btn_start.setEnabled(True)
        self.btn_select.setEnabled(True)
        self.label.setText(f"Fehler: {message}")

    def select_mapping_file(self):
        # 1. Passwort abfragen
        password, ok = QInputDialog.getText(
            self, 
            "Sicherheitsabfrage", 
            "Bitte Admin-Passwort eingeben:", 
            QLineEdit.EchoMode.Password
        )

        # 2. Prüfen, ob "OK" gedrückt wurde und das Passwort stimmt
        if ok and password == self.password:
            # 3. Erst jetzt den Dateidialog öffnen
            file_path, _ = QFileDialog.getOpenFileName(
                self, 
                "Mapping-Datei auswählen", 
                "", 
                "JSON Dateien (*.json);;Alle Dateien (*)"
            )

            if file_path:
                self.apply_config(file_path)
                
        elif ok:
            # Falls das Passwort falsch war
            QMessageBox.warning(self, "Zugriff verweigert", "Das eingegebene Passwort ist falsch.")


    def apply_config(self, path):
        """Lädt die Konfiguration und aktualisiert UI sowie Settings."""
        try:
            self.config = ConfigLoader.load_config(path)
            
            # Pfad in QSettings speichern
            self.settings.setValue("last_mapping_path", path)
            
            # UI aktualisieren
            self.label_status.setText(f"Geladen: {path}")
            self.label_status.setStyleSheet("color: green; font-style: normal;")
            
        except Exception as e:
            QMessageBox.critical(self, "Fehler", f"Datei konnte nicht geladen werden:\n{str(e)}")
            self.label_status.setText("Fehler beim Laden der Datei")
            self.label_status.setStyleSheet("color: red;")

    def load_last_config(self):
        """
        Sucht beim Start nach der Konfiguration. 
        1. In den QSettings (falls schon mal eine gewählt wurde).
        2. Falls nicht, wird im Skript-Ordner nach 'mapping.json' gesucht.
        """
        # Den Ordner ermitteln, in dem dieses Skript liegt
        script_dir = os.path.dirname(os.path.abspath(__file__))
        default_path = os.path.join(script_dir, "mapping.json")

        # settings.value() erlaubt einen zweiten Parameter als Standardwert (Fallback)
        # Wenn "last_mapping_path" nicht existiert, wird default_path zurückgegeben
        last_path = self.settings.value("last_mapping_path", default_path)

        if last_path and os.path.exists(last_path):
            self.apply_config(last_path)
        else:
            self.label_status.setText("Keine Mapping-Datei gefunden. Bitte manuell auswählen.")

def main():
    # 1. Instanz erstellen
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 2. Fenster erstellen
    app.main_window = MainWindow()
    app.main_window.show()
    
    # 3. WICHTIG: Die App-Instanz ZURÜCKGEBEN (nicht sys.exit aufrufen)
    return app

# Dieser Teil bleibt für den direkten Start via 'python main_window.py' erhalten
if __name__ == "__main__":
    app = main()
    sys.exit(app.exec())

"""if __name__ == "__main__":
    # Eine Instanz der Anwendung erstellen
    app = QApplication(sys.argv)
    
    # Das Stylesheet setzen (optional, für einen moderneren Look)
    app.setStyle("Fusion")
    
    # Hauptfenster erstellen und anzeigen
    window = MainWindow()
    window.show()
    
    # Den Event-Loop der Anwendung starten
    sys.exit(app.exec())"""