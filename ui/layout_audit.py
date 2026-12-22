"""Optional real Qt geometry audit and screenshots. Run with --layout-audit."""
from pathlib import Path
import json
from PyQt6.QtWidgets import QPushButton,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QScrollArea,QWidget,QLabel
from PyQt6.QtCore import QPoint
from .workspace import ROOT

def audit(window,app):
    directory=ROOT/'output/layout_audit';directory.mkdir(parents=True,exist_ok=True);results=[]
    controls=(QPushButton,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox)
    window.showNormal()
    for w,h in ((1000,640),(1280,720),(1600,900)):
        window.resize(w,h);app.processEvents()
        for key in window.index:
            window.navigate(key);app.processEvents();page=window.stack.currentWidget();issues=[]
            if isinstance(page,QScrollArea): issues.append('Outer page scroll area')
            for ctrl in page.findChildren(QWidget):
                if not isinstance(ctrl,controls) or not ctrl.isVisible():continue
                tl=ctrl.mapTo(page,QPoint(0,0));br=ctrl.mapTo(page,QPoint(ctrl.width()-1,ctrl.height()-1))
                if not page.rect().contains(tl) or not page.rect().contains(br):issues.append('Clipped control: '+ctrl.objectName()+' '+str(getattr(ctrl,'text',lambda:'')()))
            if window.width()!=w or window.height()!=h: issues.append('Window minimum geometry differs from requested size')
            path=directory/f'{w}x{h}-{key}.png';window.grab().save(str(path));results.append(dict(page=key,requested=[w,h],actual=[window.width(),window.height()],device_pixel_ratio=window.devicePixelRatioF(),issues=issues))
    (directory/'audit.json').write_text(json.dumps(results,indent=2),encoding='utf8');count=sum(bool(r['issues']) for r in results);print(f'LAYOUT_AUDIT: {len(results)} pages/sizes, {count} with geometry issues. See {directory}',flush=True);return count
