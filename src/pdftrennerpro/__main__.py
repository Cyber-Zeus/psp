from pdftrennerpro.main_window import main
import sys

if __name__ == "__main__":
    # 1. Wir rufen deine main() auf, die das app-Objekt zurückgibt
    app = main()
    
    # 2. Wir starten den Event-Loop und sagen Python, 
    # dass es hier warten soll, bis das Fenster geschlossen wird.
    sys.exit(app.exec())