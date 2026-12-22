from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'assets'/'fonts'
FAMILIES={'body':'Inter','heading':'Space Grotesk','mono':'JetBrains Mono'}
FALLBACK={'body':'Segoe UI','heading':'Segoe UI','mono':'Consolas'}
active=FALLBACK.copy()
def setup_fonts(app):
    from PyQt6.QtGui import QFontDatabase,QFont
    for p in ROOT.glob('*.ttf'):
        QFontDatabase.addApplicationFont(str(p))
    installed=set(QFontDatabase.families())
    for key,name in FAMILIES.items(): active[key]=name if name in installed else FALLBACK[key]
    font=QFont(active['body']); font.setPixelSize(14); app.setFont(font)
    return active.copy()
