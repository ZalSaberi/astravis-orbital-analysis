"""Capture the installed ASTRAVIS UI and refresh the GitHub gallery.

Run from the project venv. No orbital computations, online sync, or network
requests are initiated by this script. Existing local results may be shown.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PAGES = (
    ("home", "Mission Overview"),
    ("catalog", "Satellite Catalog"),
    ("orbit", "Orbital Mechanics"),
    ("tracking", "Satellite Visualization"),
    ("passes", "Pass Explorer"),
    ("coverage", "Regional Coverage"),
    ("emergency", "Emergency Planner"),
    ("dynamics", "Orbit Dynamics"),
    ("sensitivity", "Sensitivity Lab"),
    ("ml", "Machine Learning"),
    ("validation", "Scientific Validation"),
    ("reports", "Reports & Exports"),
    ("tests", "Diagnostics"),
)
BEGIN = "<!-- ASTRAVIS-GALLERY:BEGIN -->"
END = "<!-- ASTRAVIS-GALLERY:END -->"


def gallery_markup(keys, archived=False):
    available = dict((k, title) for k, title in PAGES if k in keys)
    status = ("Archived layout-audit screenshots from an earlier UI revision (11 pages). "
              "They are authentic captures, not current-release evidence."
              if archived else
              "Screenshots captured from the locally installed desktop application (13 pages).")
    lines = [BEGIN, "", f"> {status} Historical/synthetic examples and local reports may be shown; these images do not certify scientific acceptance.", "",
             '<p align="center">', '  <a href="docs/images/ui-collage.jpg"><img src="docs/images/ui-collage.jpg" alt="ASTRAVIS workspace gallery" width="100%"></a>', '</p>', "",
             "### Mission Overview", "", '[![Mission Overview](docs/images/home.png)](docs/images/home.png)', "",
             "### Explore the workspace", "", "<table>"]
    pairs = [(k,t) for k,t in available.items() if k != 'home']
    for i in range(0, len(pairs), 2):
        pair = pairs[i:i+2]
        lines.append('  <tr>')
        for k,t in pair:
            lines.append(f'    <td width="50%" align="center"><a href="docs/images/{k}.png"><img src="docs/images/{k}.png" alt="{t}" width="100%"></a><br><b>{t}</b></td>')
        if len(pair) == 1:
            lines.append('    <td width="50%"></td>')
        lines.append('  </tr>')
    lines += ['</table>', '', '<sub>Click any screenshot to inspect the full-size image.</sub>', '', END]
    return '\n'.join(lines)


def replace_gallery(text, block):
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) >= text.index(END):
        raise ValueError('README gallery markers missing or ambiguous; no files changed.')
    return text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]


def capture(directory, width, height):
    from PyQt6.QtWidgets import QApplication
    from ui.main_window import MainWindow
    from ui.fonts import setup_fonts
    app = QApplication.instance() or QApplication(['ASTRAVIS README gallery'])
    app.setApplicationName('ASTRAVIS')
    app.setStyle('Fusion')
    setup_fonts(app)
    window = MainWindow()
    missing = [k for k,_ in PAGES if k not in window.index]
    if missing:
        raise RuntimeError('Installed UI lacks required pages: ' + ', '.join(missing))
    window.showNormal()
    window.resize(width, height)
    window.show()
    app.processEvents()
    try:
        for key,title in PAGES:
            window.navigate(key)
            if key == "tracking":
                window.tracking.tabs.setCurrentIndex(1)  # 3D globe; no network or propagation
            # Settle layouts and synchronous paints; do not press Run or Sync.
            for _ in range(5):
                app.processEvents()
                time.sleep(0.06)
            pixmap = window.grab()
            path = directory / f'{key}.png'
            if pixmap.isNull() or not pixmap.save(str(path), 'PNG'):
                raise RuntimeError(f'Could not capture {title}')
            print(f'CAPTURED {title}: {pixmap.width()} x {pixmap.height()}', flush=True)
    finally:
        window.close()
        app.processEvents()
    return app


def import_audit(directory, source, archived=False):
    keys = [k for k,_ in PAGES if (source / f'1600x900-{k}.png').is_file()]
    expected = [k for k,_ in PAGES if not archived or k not in ('tracking','emergency')]
    if any(k not in keys for k in expected):
        raise RuntimeError('Audit does not contain every expected 1600x900 screenshot.')
    for k in keys:
        shutil.copyfile(source / f'1600x900-{k}.png', directory / f'{k}.png')
    return keys


def selected(keys):
    priority = ('home','tracking','orbit','passes','coverage','emergency','sensitivity','dynamics')
    return [k for k in priority if k in keys][:6]


def collage_pillow(directory, keys, archived):
    from PIL import Image, ImageDraw, ImageFont
    tiles = selected(keys)
    image = Image.new('RGB', (1800, 880), '#101326')
    draw = ImageDraw.Draw(image)
    def font(size, bold=False):
        paths = [Path('C:/Windows/Fonts') / ('segoeuib.ttf' if bold else 'segoeui.ttf'),
                 Path('/usr/share/fonts/truetype/dejavu') / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')]
        for path in paths:
            if path.exists(): return ImageFont.truetype(str(path), size)
        return ImageFont.load_default(size=size)
    draw.text((40,27),'ASTRAVIS  /  WORKSPACE GALLERY',font=font(36,True),fill='#F2F1FF')
    draw.text((42,77),'ARCHIVED UI CAPTURES' if archived else 'LOCAL APPLICATION CAPTURES',font=font(20),fill='#B7B0F7')
    for i,key in enumerate(tiles):
        x=40+(i%3)*580; y=125+(i//3)*365
        draw.rounded_rectangle((x,y,x+560,y+350),radius=14,fill='#1D2140',outline='#393D69',width=2)
        with Image.open(directory / f'{key}.png') as src:
            src.verify()
        with Image.open(directory / f'{key}.png') as src:
            im=src.convert('RGB'); im.thumbnail((540,304),Image.Resampling.LANCZOS)
            image.paste(im,(x+(560-im.width)//2,y+8+(304-im.height)//2))
        draw.text((x+15,y+320),dict(PAGES)[key],font=font(20,True),fill='#E9E8FF')
    image.save(directory/'ui-collage.jpg',quality=92,optimize=True)


def collage_qt(directory, keys, archived):
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt, QRectF
    from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPen
    app = QApplication.instance() or QApplication(['ASTRAVIS collage'])
    image=QImage(1800,880,QImage.Format.Format_RGB32); image.fill(QColor('#101326'))
    p=QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    def text(x,y,w,h,value,size,bold=False,color='#F2F1FF'):
        f=QFont('Segoe UI');f.setPixelSize(size);f.setBold(bold);p.setFont(f);p.setPen(QColor(color));p.drawText(QRectF(x,y,w,h),int(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter),value)
    try:
        text(40,20,1500,50,'ASTRAVIS  /  WORKSPACE GALLERY',36,True)
        text(42,72,1500,32,'ARCHIVED UI CAPTURES' if archived else 'LOCAL APPLICATION CAPTURES',20,color='#B7B0F7')
        for i,key in enumerate(selected(keys)):
            x=40+(i%3)*580; y=125+(i//3)*365
            p.setPen(QPen(QColor('#393D69'),2));p.setBrush(QColor('#1D2140'));p.drawRoundedRect(QRectF(x,y,560,350),14,14)
            src=QImage(str(directory/f'{key}.png'))
            if src.isNull(): raise RuntimeError(f'Invalid screenshot: {key}')
            im=src.scaled(540,304,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            p.drawImage(x+(560-im.width())//2,y+8+(304-im.height())//2,im)
            text(x+15,y+314,530,36,dict(PAGES)[key],20,True,'#E9E8FF')
    finally:
        p.end()
    if not image.save(str(directory/'ui-collage.jpg'),'JPEG',92): raise RuntimeError('Collage could not be saved.')
    return app


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--width',type=int,default=1600)
    parser.add_argument('--height',type=int,default=900)
    parser.add_argument('--from-audit',type=Path,help='Import existing 1600x900-*.png screenshots instead of launching the UI.')
    parser.add_argument('--archived',action='store_true',help='Label an earlier 11-page layout audit as archival.')
    args=parser.parse_args()
    if args.archived and args.from_audit is None: parser.error('--archived requires --from-audit')
    if args.width<1000 or args.height<640: parser.error('Minimum size: 1000x640')
    sys.path.insert(0,str(ROOT))
    readme=ROOT/'README.md'; text=readme.read_text(encoding='utf-8-sig')
    replace_gallery(text,BEGIN+'\n'+END)  # fail before any capture if markers are absent
    target=ROOT/'docs/images'; target.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='astravis-gallery-') as tmp:
        directory=Path(tmp)
        app=None
        if args.from_audit:
            keys=import_audit(directory,args.from_audit,args.archived)
        else:
            app=capture(directory,args.width,args.height)
            keys=[k for k,_ in PAGES]
        try:
            import PIL
        except ImportError:
            app=collage_qt(directory,keys,args.archived) or app
        else:
            collage_pillow(directory,keys,args.archived)
        block=gallery_markup(keys,args.archived)
        updated=replace_gallery(text,block)
        for name in [*(f'{k}.png' for k in keys),'ui-collage.jpg']:
            if not (directory/name).is_file() or (directory/name).stat().st_size==0:
                raise RuntimeError(f'Missing image {name}')
        for name in [*(f'{k}.png' for k in keys),'ui-collage.jpg']:
            shutil.copyfile(directory/name,target/name)
        (target/'gallery.json').write_text(json.dumps({'mode':'archived layout audit' if args.archived else 'local application capture' if not args.from_audit else 'local layout audit import','prepared_utc':datetime.now(timezone.utc).isoformat(),'pages':keys,'note':'Historical and synthetic examples may be present. Not scientific acceptance evidence.'},indent=2)+'\n',encoding='utf-8')
        readme.write_text(updated,encoding='utf-8')
    print(f'README_GALLERY_OK: {len(keys)} screenshots + collage. Review the images before publishing.')

if __name__=='__main__':
    main()
