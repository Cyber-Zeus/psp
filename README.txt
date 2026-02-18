INSTALLATION:

1. Downloaden der .deb aus dem Ordner und abspeichern (z.B. in ~/Downloads)
2. Kommandozeile öffnen
3. Installieren:
	nutzer@rechner# sudo apt install ~/Downloads/pdftrennerpro_0.0.1-1~kali-kali-rolling_amd64.deb
4. Ausführen der Datei aus der Kommandozeile heraus:
	nutzer@rechner# pdftrennerpro
5. Lediglich Funktion für Lohnabrechnungen funktioniert zurzeit, dafür Checkbox "Nur für Gehaltsabrechnung" anklicken.
6. Bedienung:
	1. Auswählen der Datei
	2. Auswählen des Modus (zurzeit nur Lohnabrechnung)
	3. Analyse starten
	4. Viewer öffnet sich
	5. ggf. Bearbeiten der Dokumente. Auswahl der Dokumente erfolgt mittels Maus. Regulärer Ablauf:
		1. Überprüfen auf Vollständigkeit (Pfeiltasten links/rechts)
		2. (Bearbeiten (Taste L,R,W,E)(Zum Einfügen weiterer Seiten Pfeiltasten oben/unten (Einfügen mittels V,H, Abbruch ESC)))
		3. Freigeben (Taste F)
	6. Nächstes Dokument erscheint automatisch im Viewer, siehe Punkt 6.5.1
	7. Nach Freigabe aller erkannten Dokumente optional Einblenden der Unbekannten mittels Y, ggf. Zuweisung mittels W
	8. Export via STRG + S (alternativ Button)
		1. Wird Unbekannt mittels F freigegeben, wird Unbekannt als eine zusammenhängende Datei exportiert
		2. Wird Checkbox "Unbekannte Seiten exportieren" ausgewählt, erfolgt Export der einzelnen Seiten, also Unbekannt_S1, Unbekannt_S2, etc.
	9. Speicherort wählen
	10. Viewer schließen
	11. Nächste Datei zur Bearbeitung auswählen.

