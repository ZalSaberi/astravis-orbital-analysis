"""Targeted, reversible source update. Run from the ASTRAVIS root."""
from pathlib import Path
from datetime import datetime
import re
import shutil
import sys

ROOT=Path.cwd()
HERE=Path(__file__).resolve().parent


def replace_once(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f'Expected exactly one occurrence: {old[:100]}')
    return text.replace(old,new,1)


def transform(text):
    if 'ASTRAVIS_OVERVIEW_IDENTITY_V1' in text:
        return text
    text=replace_once(text,'from . import runs','from . import runs\nfrom .overview_identity import creator_card, navigation_area, add_rfp_requirements, recorded_tests, recorded_validation\n# ASTRAVIS_OVERVIEW_IDENTITY_V1')
    # The user's custom logo block is intentionally not touched.
    start=text.index('        for group,items in groups:')
    end=text.index('        main=QVBoxLayout()',start)
    section=text[start:end]
    m=re.search(r"sl\.addStretch\(\); sl\.addWidget\(label\('GROVITY / SEPEHR','eyebrow'\)\); sl\.addWidget\(label\('(v[\d.]+)\s+•\s+Research preview','muted'\)\); shell\.addWidget\(side\)",section)
    if not m: raise ValueError('Original sidebar footer not found; no files changed.')
    nav=section[:m.start()].replace('sl.addWidget','nav_layout.addWidget').replace('sl.addSpacing','nav_layout.addSpacing')
    text=text[:start]+'        nav_layout = navigation_area(sl)\n'+nav+'nav_layout.addStretch(); self.creator_info = creator_card('+repr(m[1])+'); sl.addWidget(self.creator_info); shell.addWidget(side)\n'+text[end:]
    text=replace_once(text,"[('CAPACITY','100','Supported batch size'),('WINDOW','7 days','Maximum batch duration'),('ML TEST MAE','—','From local full report'),('VALIDATION','Pending','Reference evidence required')]", "[('ANALYSIS CAPACITY','100','RFP minimum: 50 satellites'),('ANALYSIS WINDOW','7 days','Configurable duration'),('SOFTWARE QUALITY','—','Last recorded test results'),('SCIENTIFIC VALIDATION','Pending','Independent reference')]")
    text=replace_once(text,"pl.addWidget(label('Latest local benchmark · scenario dependent','muted',True)); pl.addStretch(); pl.addWidget(BrandArtwork('home'),0,Qt.AlignmentFlag.AlignHCenter)","pl.addWidget(label('Latest local timing · not formal acceptance','muted',True)); pl.addStretch(1); add_rfp_requirements(pl)")
    text=replace_once(text,"metrics=model_metrics(); self.cards[2].setText(f'{metrics[-1][1]:.2f} pp' if metrics else '—')", "metrics=model_metrics(); quality,detail=recorded_tests(ROOT); self.cards[2].setText(quality); self.cards[2].setToolTip(detail)")
    start=text.index('        completed=[]',text.index('    def refresh_home(self):'))
    end=text.index('        scale=max(',start)
    text=text[:start]+"        validation_status,validation_detail=recorded_validation(ROOT); self.cards[3].setText(validation_status); self.cards[3].setToolTip(validation_detail)\n"+text[end:]
    return text


def main():
    mainfile=ROOT/'ui/main_window.py'; qss=ROOT/'ui/pleiades.qss'; helper=ROOT/'ui/overview_identity.py'
    try:
        source=mainfile.read_text(encoding='utf-8'); updated=transform(source); compile(updated,str(mainfile),'exec')
        # Import helper from update package rather than target, before modifying target.
        sys.path.insert(0,str(HERE/'ui')); from overview_identity import STYLE
        style=qss.read_text(encoding='utf-8'); newstyle=style if 'Overview identity and RFP presentation' in style else style+'\n'+STYLE
        helper_source=(HERE/'ui/overview_identity.py').read_text(encoding='utf-8'); compile(helper_source,str(helper),'exec')
        if not (ROOT/'astravis_app.py').is_file(): raise ValueError('Run from ASTRAVIS project root.')
        backup=ROOT/'output'/'ui_backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f'); backup.mkdir(parents=True)
        files={mainfile:updated,qss:newstyle,helper:helper_source,ROOT/'tests/test_overview_identity.py':(HERE/'tests/test_overview_identity.py').read_text(encoding='utf-8')}
        for path in files:
            if path.exists(): shutil.copy2(path,backup/path.name)
        changed=[]
        try:
            for path,content in files.items():
                changed.append(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(content,encoding='utf-8')
        except OSError:
            for path in changed:
                saved=backup/path.name
                if saved.exists(): shutil.copy2(saved,path)
                elif path.exists(): path.unlink()
            raise
        print('OVERVIEW_UPDATE_OK | Backup:',backup)
    except (OSError,ValueError,SyntaxError) as e:
        print('UPDATE_STOPPED:',e,file=sys.stderr); return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
