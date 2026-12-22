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
    """Responsive panorama, with safe-band cropping and a softly blended backdrop."""
    def __init__(self):
        super().__init__(); self.image=QPixmap(str(ROOT/'assets/hero.webp'))
        self.setMinimumHeight(100); self.setMaximumHeight(430)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Expanding); self.setObjectName('banner')
        self.setAccessibleName('ASTRAVIS banner: artistic view of Iran from orbit')
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        bounds=QRectF(self.rect()); clip=QPainterPath(); clip.addRoundedRect(bounds,14,14); p.setClipPath(clip)
        p.fillRect(bounds,QColor('#17163F'))
        if self.image.isNull():
            p.setPen(QColor('#F5F3FF')); p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,'ASTRAVIS | Orbital Analysis Studio'); return
        if min(self.width(),self.height())<=0: return
        src,dst=hero_rects(self.width(),self.height(),self.image.width(),self.image.height())
        # Palette-matched backdrop, without a second copy of the wordmark.
        backdrop=QLinearGradient(0,0,self.width(),self.height()); backdrop.setColorAt(0,QColor('#171332')); backdrop.setColorAt(.5,QColor('#252266')); backdrop.setColorAt(1,QColor('#1B234D')); p.fillRect(bounds,backdrop)
        source=QRectF(src.x,src.y,src.w,src.h); target=QRectF(dst.x,dst.y,dst.w,dst.h)
        if dst.x>1 or dst.y>1:
            # Feather only the outer edges of the contained image into its backdrop.
            # Render at device pixel ratio for high-DPI screens.
            dpr=self.devicePixelRatioF(); layer=QImage(max(1,round(dst.w*dpr)),max(1,round(dst.h*dpr)),QImage.Format.Format_ARGB32_Premultiplied)
            layer.setDevicePixelRatio(dpr); layer.fill(Qt.GlobalColor.transparent)
            lp=QPainter(layer); lp.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            area=QRectF(0,0,layer.width()/dpr,layer.height()/dpr); lp.drawPixmap(area,self.image,source)
            lp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            if dst.x>1:
                g=QLinearGradient(0,0,area.width(),0); f=min(.035,20/max(1,area.width())); g.setColorAt(0,QColor(0,0,0,0)); g.setColorAt(f,QColor(0,0,0,255)); g.setColorAt(1-f,QColor(0,0,0,255)); g.setColorAt(1,QColor(0,0,0,0)); lp.fillRect(area,g)
            if dst.y>1:
                g=QLinearGradient(0,0,0,area.height()); f=min(.035,12/max(1,area.height())); g.setColorAt(0,QColor(0,0,0,0)); g.setColorAt(f,QColor(0,0,0,255)); g.setColorAt(1-f,QColor(0,0,0,255)); g.setColorAt(1,QColor(0,0,0,0)); lp.fillRect(area,g)
            lp.end(); p.drawImage(target,layer,QRectF(0,0,layer.width(),layer.height()))
        else: p.drawPixmap(target,self.image,source)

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
