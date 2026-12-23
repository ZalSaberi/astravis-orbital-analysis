from PyQt6.QtCore import Qt, QRectF, QPointF, QByteArray
from PyQt6.QtGui import QPainter,QPixmap,QColor,QPainterPath,QImage,QLinearGradient
from PyQt6.QtWidgets import QWidget,QSizePolicy,QToolTip
from PyQt6.QtSvgWidgets import QSvgWidget
from .workspace import ROOT

from .branding_geometry import hero_rects, LOGO_SIZE, FOOTER_SIZE

class BrandArtwork(QSvgWidget):
    """A fixed-size, transparent SVG; never participates in layout stretching."""
    def __init__(self, key):
        super().__init__(); self.key=key
        self.setObjectName('brandArtwork' if key=='logo' else 'footerArtwork')
        self.setFixedSize(*(LOGO_SIZE if key=='logo' else FOOTER_SIZE))
        self.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet('background: transparent; border: none;')
        self.setAccessibleName('ASTRAVIS Orbital Analysis Studio' if key=='logo' else 'Decorative '+key+' emblem')
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.set_theme('dark')
    def set_theme(self, theme):
        svg=(ROOT/'assets/branding'/f'{self.key}.svg').read_text(encoding='utf8')
        if theme=='light': svg=svg.replace('#F5F3FF','#252266').replace('#B8A7FF','#6554AC')
        self.load(QByteArray(svg.encode('utf8'))); self.update()

class Banner(QWidget):
    """Full-bleed artwork and separate, resolution-independent title overlay."""
    def __init__(self):
        super().__init__()
        self.image = QPixmap(str(ROOT / 'assets' / 'hero_iran.webp'))
        self.setMinimumHeight(100)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.setObjectName('banner')
        self.setAccessibleName('ASTRAVIS Orbital Analysis Studio — illustrative orbital artwork')
        self.setToolTip('Illustrative artwork, not live satellite imagery.')

    def paintEvent(self, event):
        from PyQt6.QtGui import QFont, QFontMetricsF
        from .fonts import active
        from .banner_geometry import cover_rect
        w, h = self.width(), self.height()
        if min(w, h) <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        bounds = QRectF(0, 0, w, h)
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 14, 14)
        p.setClipPath(clip)
        p.fillRect(bounds, QColor('#11152E'))
        if not self.image.isNull():
            s = cover_rect(w, h, self.image.width(), self.image.height())
            p.drawPixmap(bounds, self.image, QRectF(s.x, s.y, s.w, s.h))
        # A local contrast overlay protects text without dimming Iran on the right.
        shade = QLinearGradient(0, 0, w, 0)
        shade.setColorAt(0, QColor(9, 12, 31, 220))
        shade.setColorAt(.28, QColor(9, 12, 31, 185))
        shade.setColorAt(.54, QColor(9, 12, 31, 48))
        shade.setColorAt(.72, QColor(9, 12, 31, 0))
        shade.setColorAt(1, QColor(9, 12, 31, 0))
        p.fillRect(bounds, shade)
        margin = max(12., min(56., w * .045, h * .12))
        available = max(1., min(w - 2 * margin, w * (.52 if w < 850 else .46)))
        # All text is rendered at the current widget size, never baked into the image.
        lines = [
            ('ASTRAVIS', active['heading'], 64, .25, True, '#F5F3FF'),
            ('Orbital Analysis Studio', active['body'], 30, .115, False, '#DCE3F6'),
            ('LEO Satellite Access & Coverage Analysis', active['body'], 17, .067, False, '#DCE3F6'),
            ('for Emergency Communication Planning', active['body'], 17, .067, False, '#DCE3F6'),
        ]
        # Fit both width and height at every resize, including small windows.
        prepared = []
        for text, family, cap, fraction, bold, color in lines:
            font = QFont(family)
            font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
            size = max(1, min(cap, round(h * fraction), round(w * (.077 if bold else .038))))
            font.setPixelSize(size)
            while size > 1 and QFontMetricsF(font).horizontalAdvance(text) > available:
                size -= 1
                font.setPixelSize(size)
            prepared.append((text, font, QColor(color)))
        gap = max(2., min(9., h * .025))
        accent_gap = max(3., min(14., h * .04))
        accent_h = max(1., min(3., h * .012))
        def total_height():
            return sum(QFontMetricsF(f).height() for _, f, _ in prepared) + 2 * gap + 2 * accent_gap + accent_h
        while total_height() > h - 2 * margin and any(f.pixelSize() > 1 for _, f, _ in prepared):
            for _, f, _ in prepared:
                f.setPixelSize(max(1, f.pixelSize() - 1))
        y = max(0., (h - total_height()) / 2)
        for index, (text, font, color) in enumerate(prepared):
            if index == 2:
                y += accent_gap
                p.fillRect(QRectF(margin, y, min(96., available * .28), accent_h), QColor('#8DABF5'))
                y += accent_h + accent_gap
            p.setFont(font)
            p.setPen(color)
            fm = QFontMetricsF(font)
            p.drawText(QPointF(margin, y + fm.ascent()), text)
            y += fm.height()
            if index in (0, 2):
                y += gap
        p.end()

class ZoomChart(QSvgWidget):
    def __init__(self):
        super().__init__(); self.original=None; self.drag=None; self.hits=[]; self.setMouseTracking(True); self.setToolTip('Wheel: zoom · drag: pan · double click: reset. Exact values are in the data table or report.'); self.setCursor(Qt.CursorShape.OpenHandCursor)
    def set_hits(self,svg):
        from xml.etree import ElementTree as ET
        self.hits=[]
        try:
            for el in ET.fromstring(svg).iter():
                if 'data-tip' in el.attrib: self.hits.append((float(el.attrib['data-x']),float(el.attrib['data-y']),el.attrib['data-tip']))
        except (ValueError,KeyError,ET.ParseError): self.hits=[]
    def reset_view(self):
        self.original=QRectF(self.renderer().viewBoxF()); self.drag=None
    def wheelEvent(self,event):
        if not self.original or not self.renderer().isValid(): return
        v=self.renderer().viewBoxF(); factor=.8 if event.angleDelta().y()>0 else 1.25
        width=max(self.original.width()/8,min(self.original.width(),v.width()*factor)); height=width*self.original.height()/self.original.width(); center=v.center(); self.renderer().setViewBox(QRectF(center.x()-width/2,center.y()-height/2,width,height)); self.update(); event.accept()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton: self.drag=event.position(); self.setCursor(Qt.CursorShape.ClosedHandCursor)
    def mouseMoveEvent(self,event):
        if self.drag is not None:
            delta=event.position()-self.drag; self.drag=event.position(); v=self.renderer().viewBoxF(); scale=max(v.width()/max(1,self.width()),v.height()/max(1,self.height())); v.translate(-delta.x()*scale,-delta.y()*scale); self.renderer().setViewBox(v); self.update()
        elif self.hits and self.renderer().isValid():
            v=self.renderer().viewBoxF(); factor=min(self.width()/max(1,v.width()),self.height()/max(1,v.height())); ox=(self.width()-v.width()*factor)/2; oy=(self.height()-v.height()*factor)/2; pt=event.position(); x=v.x()+(pt.x()-ox)/max(factor,1e-12); y=v.y()+(pt.y()-oy)/max(factor,1e-12)
            near=min(self.hits,key=lambda h:(h[0]-x)**2+(h[1]-y)**2)
            if ((near[0]-x)**2+(near[1]-y)**2)**.5*factor<14: QToolTip.showText(event.globalPosition().toPoint(),near[2],self)
            else: QToolTip.hideText()
    def mouseReleaseEvent(self,event): self.drag=None; self.setCursor(Qt.CursorShape.OpenHandCursor)
    def mouseDoubleClickEvent(self,event):
        if self.original: self.renderer().setViewBox(self.original); self.update()
