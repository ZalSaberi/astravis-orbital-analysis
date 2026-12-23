"""Presentation helpers; no changes to scientific acceptance or calculations."""
from pathlib import Path
import re
import json
import hashlib

CREATOR_LINKS = (
    ('GitHub', 'github.com/ZalSaberi', 'https://github.com/ZalSaberi'),
    ('Email', 'Zal.saberi.s@gmail.com', 'mailto:Zal.saberi.s@gmail.com'),
    ('LinkedIn', 'linkedin.com/in/saberisara', 'https://www.linkedin.com/in/saberisara/'),
)


def recorded_tests(root):
    """Return passed/total from the newest completed unittest transcript.

    PowerShell 5 writes UTF-16; PowerShell 7 usually writes UTF-8.
    An incomplete newer file must not masquerade as an older success.
    """
    try:
        files = list((Path(root) / 'output').glob('test-results*.txt'))
        path = max(files, key=lambda p: p.stat().st_mtime)
        raw = path.read_bytes()
        text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
        matches = list(re.finditer(r'^Ran (\d+) tests? in [0-9.]+s\s*\r?\n\s*(OK|FAILED)(?: \(([^\r\n]*)\))?\s*$', text, re.M))
        if not matches:
            return '—', f'Incomplete test transcript: {path.name}'
        m = matches[-1]
        if re.search(r'^Ran \d+ tests? in ', text[m.end():], re.M):
            return '—', f'Incomplete latest run: {path.name}'
        total = int(m[1]); counts = {k.strip(): int(v) for k,v in re.findall(r'([a-zA-Z ]+)=(\d+)', m[3] or '')}
        known = {'failures','errors','skipped','expected failures','unexpected successes'}
        excluded = sum(counts.values())
        if set(counts) - known or excluded > total or (m[2]=='FAILED' and not excluded):
            return '—', f'Unrecognized test summary: {path.name}'
        passed = total - excluded
        return f'{passed}/{total}', f'Last recorded unittest run: {path.name} · {m[2]}'
    except (OSError, ValueError, UnicodeError):
        return '—', 'No readable local unittest transcript.'


def recorded_validation(root):
    """Show submitted evidence only; never infer scientific acceptance."""
    folder = Path(root) / 'output' / 'validation'
    try:
        report = json.loads((folder/'acceptance_report.json').read_text(encoding='utf-8-sig'))
        for file,key in [('manifest.json','manifest_sha256'),('astravis.csv','astravis_sha256')]:
            if hashlib.sha256((folder/file).read_bytes()).hexdigest() != report.get(key):
                return 'Pending', 'Acceptance report is stale or does not match local files.'
        refs = report.get('references', {})
        statuses = [r.get('status') for r in refs.values()]
        if not statuses or all(s=='MISSING' for s in statuses):
            return 'Pending', 'Independent reference evidence required.'
        return 'Review', 'Submitted reference evidence requires scientific review.'
    except (OSError, ValueError, TypeError, AttributeError):
        return 'Pending', 'No verified local acceptance report.'


def navigation_area(parent_layout):
    from PyQt6.QtWidgets import QScrollArea, QWidget, QVBoxLayout, QFrame, QSizePolicy
    from PyQt6.QtCore import Qt
    area = QScrollArea(); area.setObjectName('sidebarNavigation')
    area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    area.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
    area.setMinimumHeight(60)
    content=QWidget(); content.setObjectName('sidebarNavigationContent')
    layout=QVBoxLayout(content); layout.setContentsMargins(0,0,0,0); layout.setSpacing(1)
    area.setWidget(content); parent_layout.addWidget(area,1)
    return layout


def creator_card(version):
    from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QSizePolicy, QPushButton
    from PyQt6.QtCore import Qt, QUrl
    from PyQt6.QtGui import QDesktopServices
    card=QFrame(); card.setObjectName('creatorCard')
    layout=QVBoxLayout(card); layout.setContentsMargins(8,7,8,7); layout.setSpacing(2)
    def add(text, name, wrap=False):
        w=QLabel(text); w.setObjectName(name); w.setWordWrap(wrap)
        w.setTextFormat(Qt.TextFormat.PlainText); w.setMinimumWidth(0)
        w.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        layout.addWidget(w); return w
    add('CREATOR INFO','creatorHeading')
    add('Sara Saberi','creatorName')
    add('ASTRAVIS · Orbital Analysis Studio','creatorMeta',True)
    for title, display, url in CREATOR_LINKS:
        w=QPushButton(display); w.setObjectName('creatorLink'); w.setFlat(True)
        w.setMinimumWidth(0); w.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        w.setCursor(Qt.CursorShape.PointingHandCursor)
        w.clicked.connect(lambda checked=False, target=url: QDesktopServices.openUrl(QUrl(target)))
        w.setToolTip(f'{title}: {url}'); w.setAccessibleName(f'{title}: {display}')
        layout.addWidget(w)
    add('GROVITY / SEPEHR · '+version,'creatorMeta',True)
    return card


def add_rfp_requirements(layout):
    from PyQt6.QtWidgets import QFrame,QLabel,QHBoxLayout,QVBoxLayout,QSizePolicy
    from PyQt6.QtCore import Qt
    def txt(text,name):
        w=QLabel(text); w.setObjectName(name); w.setWordWrap(True); w.setTextFormat(Qt.TextFormat.PlainText)
        w.setMinimumWidth(0); w.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        return w
    line=QFrame(); line.setObjectName('rfpDivider'); line.setFixedHeight(1); layout.addWidget(line)
    layout.addWidget(txt('RFP ENGINEERING REQUIREMENTS','eyebrow'))
    row=QHBoxLayout(); row.setSpacing(6)
    for name,value in [('Computation target','≤ 10 s'),('Access timing target','≤ 30 s')]:
        card=QFrame(); card.setObjectName('rfpTarget'); v=QVBoxLayout(card); v.setContentsMargins(7,4,7,4); v.setSpacing(1)
        v.addWidget(txt(name,'rfpMeta')); v.addWidget(txt(value,'rfpValue')); row.addWidget(card,1)
    layout.addLayout(row)
    layout.addWidget(txt('SGP4  ·  WGS84  ·  Geometric visibility','rfpMeta'))
    layout.addWidget(txt('Targets only · independent validation required.','rfpMeta'))


STYLE = '''
/* Overview identity and RFP presentation */
QScrollArea#sidebarNavigation, QWidget#sidebarNavigationContent { background: @SIDE@; border: none; }
QFrame#creatorCard { background: @FIELD@; border: 1px solid @BORDER@; border-radius: 9px; }
QLabel#creatorHeading { font-size: 10px; font-weight: 700; color: @ACCENT@; }
QLabel#creatorName { font-size: 14px; font-weight: 700; color: @TEXT@; }
QLabel#creatorMeta, QLabel#rfpMeta { font-size: 11px; color: @MUTED@; }
QPushButton#creatorLink { font-size: 11px; font-weight: 500; text-align: left; text-decoration: underline; color: @ACCENT@; background: transparent; border: 0; padding: 1px 0; }
QPushButton#creatorLink:hover, QPushButton#creatorLink:focus { background: @HOVER@; color: @TEXT@; }
QFrame#rfpDivider { background: @BORDER@; border: none; }
QFrame#rfpTarget { background: @FIELD@; border: 1px solid @BORDER@; border-radius: 7px; }
QLabel#rfpValue { font-size: 22px; font-weight: 700; color: @ACCENT@; }
'''
