"""Interactive tracking workspace. All expensive calculations run in QProcess."""
import json,sys,uuid,math
from datetime import datetime,timezone,timedelta
from pathlib import Path
import numpy as np
from PyQt6.QtCore import Qt,QTimer,QProcess,QPointF,QRectF
from PyQt6.QtGui import QPainter,QPainterPath,QColor,QPen,QFont,QImage,QPixmap,QRadialGradient,QPolygonF
from PyQt6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,QComboBox,QLineEdit,QListWidget,QListWidgetItem,QAbstractItemView,QSlider,QTabWidget,QSizePolicy,QFileDialog,QMessageBox,QTableWidget,QTableWidgetItem,QHeaderView,QInputDialog)
from .workspace import ROOT
from .visual_widgets import BrandArtwork
from .tracking_geometry import globe_pixels
from tracking import camera,visible,split_dateline,parse_time,sample_index,R,MAX_OBJECTS,xyz,footprint
from catalog import Catalog

COLORS=['#B8A7FF','#62E1D2','#FFC28C','#80BBFF','#F18FC1','#D5E58B','#E7D5FF','#9DE8FF']

def text(s,style=''):
    x=QLabel(s);x.setObjectName(style);x.setWordWrap(True);return x

def btn(s,fn,primary=False):
    b=QPushButton(s);b.clicked.connect(fn);b.setObjectName('primary' if primary else '');return b

def panel():
    w=QFrame();w.setObjectName('panel');l=QVBoxLayout(w);l.setContentsMargins(10,8,10,8);l.setSpacing(5);return w,l

class OrbitCanvas(QWidget):
    def __init__(self,globe=False):
        super().__init__();self.globe=globe;self.report=None;self.index=0;self.lon=53.;self.lat=30.;self.zoom=1.;self.drag=None;self.pan=QPointF();self.cached=None;self.cache_key=None;self.selected=None;self.show_tracks=True;self.show_footprint=False
        self.setMinimumSize(120,120);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True);self.set_layer(ROOT/'assets/maps/blue_marble.jpg','NASA Blue Marble · historical composite')
        self.setToolTip('Drag to rotate globe or pan map. Mouse wheel zooms; double click resets.')
    def set_layer(self,path,source):
        pix=QPixmap(str(path))
        if pix.isNull():raise ValueError('Earth texture unavailable: '+str(path))
        # Composite transparent/no-data pixels on dark neutral background, not invented geography.
        im=pix.toImage().convertToFormat(QImage.Format.Format_RGBA8888);ptr=im.bits();ptr.setsize(im.sizeInBytes());tex=np.frombuffer(ptr,np.uint8).reshape(im.height(),im.bytesPerLine())[:,:im.width()*4].reshape(im.height(),im.width(),4).copy()
        alpha=tex[:,:,3];missing=alpha<255
        if np.any(missing):
            a=alpha[missing,None].astype(np.float32)/255;tex[missing,:3]=(tex[missing,:3]*a+np.array([17,20,47])*(1-a)).astype(np.uint8);tex[:,:,3]=255
            q=QImage(tex.tobytes(),im.width(),im.height(),im.width()*4,QImage.Format.Format_RGBA8888).copy();pix=QPixmap.fromImage(q)
        self.map=pix;self.texture=tex;self.layer_source=source;self.cache_key=None;self.cached=None;self.update()
    def set_report(self,report):self.report=report;self.index=0;self.update()
    def set_index(self,index):self.index=index;self.update()
    def reset(self):self.lon=53.;self.lat=30.;self.zoom=1.;self.pan=QPointF();self.update()
    def mouseDoubleClickEvent(self,e):self.reset()
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self.drag=e.position()
    def mouseReleaseEvent(self,e):self.drag=None;self.update()
    def mouseMoveEvent(self,e):
        if self.drag is None:return
        d=e.position()-self.drag;self.drag=e.position()
        if self.globe:self.lon=(self.lon-d.x()*.45+180)%360-180;self.lat=max(-85,min(85,self.lat+d.y()*.45))
        else:self.pan+=d
        self.update()
    def wheelEvent(self,e):self.zoom=max(.6,min(3.,self.zoom*(1.15 if e.angleDelta().y()>0 else 1/1.15)));self.update();e.accept()
    def line(self,p,points,color,width=1.6):
        if len(points)<2:return
        p.setPen(QPen(QColor(color),width));p.setBrush(Qt.BrushStyle.NoBrush);p.drawPolyline(QPolygonF(points))
    def marker(self,p,point,color,name):
        p.setPen(QPen(QColor('#F5F3FF'),1));p.setBrush(QColor(color));p.drawRoundedRect(QRectF(point.x()-4,point.y()-4,8,8),1.5,1.5);p.setBrush(QColor('#80BBFF'));p.drawRect(QRectF(point.x()-13,point.y()-2.5,7,5));p.drawRect(QRectF(point.x()+6,point.y()-2.5,7,5));p.setPen(QColor('#F5F3FF'));p.setFont(QFont('Inter',9));p.drawText(point+QPointF(9,-7),name[:24])
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(),QColor('#11142F'));w,h=self.width(),self.height()
        # restrained starfield in the 3D viewport only
        if self.globe:
            for i in range(90):
                p.setPen(QColor(192,184,239,60+i%5*20));p.drawPoint(QPointF((i*71.37+11)%max(1,w),(i*37.41+4)%max(1,h)))
            radius=min(w,h)*.415*self.zoom;cx,cy=w/2,h/2;size=max(100,min(1100 if self.drag is None else 440,int(radius*2*self.devicePixelRatioF())))
            key=(size,round(self.lon,1),round(self.lat,1))
            if key!=self.cache_key:
                pixels=globe_pixels(self.texture,size,self.lon,self.lat);self.cached=QImage(pixels.tobytes(),size,size,size*4,QImage.Format.Format_RGBA8888).copy();self.cache_key=key
            glow=QRadialGradient(QPointF(cx,cy),radius*1.14);glow.setColorAt(.84,QColor(100,111,225,0));glow.setColorAt(.91,QColor(130,143,247,70));glow.setColorAt(1,QColor(130,143,247,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(glow);p.drawEllipse(QPointF(cx,cy),radius*1.14,radius*1.14)
            p.drawImage(QRectF(cx-radius,cy-radius,radius*2,radius*2),self.cached,QRectF(self.cached.rect()));p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(160,194,249,115),1.1));p.drawEllipse(QPointF(cx,cy),radius,radius)
            def project(row):
                v=camera(tuple(x/R for x in row[4:7]),self.lon,self.lat);return QPointF(cx+v[0]*radius,cy-v[1]*radius),visible(v)
            for i,obj in enumerate((self.report or {}).get('objects',[])):
                if self.selected is not None and obj['id']!=self.selected:continue
                color=COLORS[i%len(COLORS)];rows=obj['rows'];segment=[]
                if self.show_tracks:
                    for row in rows:
                        pt,ok=project(row)
                        if ok:segment.append(pt)
                        else:self.line(p,segment,color);segment=[]
                    self.line(p,segment,color)
                pt,ok=project(rows[min(self.index,len(rows)-1)])
                if ok:self.marker(p,pt,color,obj['name'])
                if self.show_footprint and (self.selected is not None or i==0):
                    row=rows[self.index];mask=self.report.get('station',{}).get('mask',0);segment=[]
                    for lo,la in footprint(row[0],row[1],row[2],mask):
                        a,b,c=camera(xyz(lo,la),self.lon,self.lat)
                        if c>=0:segment.append(QPointF(cx+a*radius,cy-b*radius))
                        else:self.line(p,segment,'#62E1D2',1);segment=[]
                    self.line(p,segment,'#62E1D2',1)
            if self.report and 'station' in self.report:
                st=self.report['station'];v=camera(xyz(st['lon'],st['lat']),self.lon,self.lat)
                if v[2]>=0:
                    q=QPointF(cx+v[0]*radius,cy-v[1]*radius);p.setPen(QPen(QColor('#62E1D2'),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(q,5,5)
            caption='3D / ITRS · '+self.layer_source+' · illustrative lighting'
        else:
            scale=min((w-24)/max(1,self.map.width()),(h-34)/max(1,self.map.height()))*self.zoom;mw,mh=self.map.width()*scale,self.map.height()*scale;left=(w-mw)/2+self.pan.x();top=(h-mh)/2+self.pan.y();r=QRectF(left,top,mw,mh);p.drawPixmap(r,self.map,QRectF(self.map.rect()));p.save();p.setClipRect(r)
            xy=lambda a,b:QPointF(left+(a+180)*mw/360,top+(90-b)*mh/180)
            for i,obj in enumerate((self.report or {}).get('objects',[])):
                if self.selected is not None and obj['id']!=self.selected:continue
                color=COLORS[i%len(COLORS)];rows=obj['rows']
                if self.show_tracks:
                    for seg in split_dateline([(row[0],row[1]) for row in rows]):self.line(p,[xy(*point) for point in seg],color)
                row=rows[min(self.index,len(rows)-1)];self.marker(p,xy(row[0],row[1]),color,obj['name'])
                if self.show_footprint and (self.selected is not None or i==0):
                    for seg in split_dateline(footprint(row[0],row[1],row[2],self.report.get('station',{}).get('mask',0))):self.line(p,[xy(*point) for point in seg],'#62E1D2',1.2)
            if self.report and 'station' in self.report:
                st=self.report['station'];q=xy(st['lon'],st['lat']);p.setPen(QPen(QColor('#62E1D2'),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(q,5,5);p.drawText(q+QPointF(8,12),'Station')
            p.restore();caption='2D / WGS84 · '+self.layer_source
        p.setFont(QFont('Inter',9));p.setPen(QColor('#D8D0FF'));p.drawText(QRectF(10,5,w-20,20),Qt.AlignmentFlag.AlignLeft,caption)
        if self.show_footprint and self.report:p.drawText(QRectF(10,h-25,w-20,20),Qt.AlignmentFlag.AlignLeft,'Aqua ring: approximate spherical geometric footprint (selected / first object)')
        if not self.report:p.drawText(QRectF(12,h-30,w-24,20),Qt.AlignmentFlag.AlignCenter,'Choose a source and build tracks to display computed positions.')

class SkyCanvas(QWidget):
    def __init__(self):
        super().__init__();self.report=None;self.index=0;self.selected=None;self.setMinimumSize(120,120)
        self.setToolTip('Faint paths: sampled above-horizon arcs. Bright paths: samples above the elevation mask. Dots: current sample. No RF link is implied.')
    def paintEvent(self,e):
        from .skyplot_geometry import angles, polar_xy, visible_segments
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.fillRect(self.rect(),QColor('#11142F'));w,h=self.width(),self.height()
        r=max(1.,min((w-50)/2,(h-100)/2));cx,cy=w/2,h/2
        p.setFont(QFont('Inter',10));p.setPen(QColor('#D8D0FF'));p.drawText(QRectF(8,4,w-16,23),Qt.AlignmentFlag.AlignLeft,'SKYPLOT / sampled geometric elevation')
        p.setBrush(Qt.BrushStyle.NoBrush)
        for el in (0,30,60):
            rr=r*(90-el)/90;p.setPen(QPen(QColor('#53577D'),1));p.drawEllipse(QPointF(cx,cy),rr,rr);p.setPen(QColor('#B9B7D9'));p.drawText(QPointF(cx+5,cy-rr+13),str(el)+'°')
        p.setPen(QPen(QColor('#53577D'),1));p.drawLine(QPointF(cx-r,cy),QPointF(cx+r,cy));p.drawLine(QPointF(cx,cy-r),QPointF(cx,cy+r))
        p.setPen(QColor('#D8D0FF'))
        for label,x,y in [('N',0,-1),('E',1,0),('S',0,1),('W',-1,0)]:p.drawText(QRectF(cx+x*(r+15)-9,cy+y*(r+15)-9,18,18),Qt.AlignmentFlag.AlignCenter,label)
        def footer(message):
            p.setPen(QColor('#D8D0FF'));p.drawText(QRectF(8,h-43,w-16,40),Qt.AlignmentFlag.AlignCenter.value|Qt.TextFlag.TextWordWrap.value,message)
        if not self.report or 'station' not in self.report:
            footer('Build tracks to display the sampled sky paths.');return
        mask=float(self.report['station']['mask']);mr=r*(90-mask)/90;p.setPen(QPen(QColor('#FFC28C'),1,Qt.PenStyle.DashLine));p.drawEllipse(QPointF(cx,cy),mr,mr)
        def point(xy):return QPointF(cx+r*xy[0],cy+r*xy[1])
        count=0;window_has_access=False;window_has_horizon=False
        for i,obj in enumerate(self.report['objects']):
            if self.selected is not None and obj['id']!=self.selected:continue
            rows=obj['rows'];color=QColor(COLORS[i%len(COLORS)])
            # In replay mode, show sampled paths for the loaded window. Current UTC stays a current-sample view.
            if self.report.get('mode') in ('historical','catalog'):
                for level in (0,mask):
                    segments=visible_segments(rows,level)
                    if level==0:window_has_horizon|=bool(segments)
                    if level==mask:window_has_access|=bool(segments)
                    ink=QColor(color);ink.setAlpha(220 if level==mask else 85);p.setPen(QPen(ink,2.4 if level==mask else 1.4));p.setBrush(ink)
                    for seg in segments:
                        if len(seg)==1:p.drawEllipse(point(seg[0]),2,2)
                        else:
                            path=QPainterPath(point(seg[0]))
                            for xy in seg[1:]:path.lineTo(point(xy))
                            p.setBrush(Qt.BrushStyle.NoBrush);p.drawPath(path);p.setBrush(ink)
            if not 0<=self.index<len(rows):continue
            a=angles(rows[self.index])
            if a is None:continue
            az,el=a;q=point(polar_xy(az,el));ink=QColor(color);ink.setAlpha(255 if el>=mask else 135)
            p.setPen(QPen(ink,1));p.setBrush(ink);p.drawEllipse(q,5,5);p.drawText(q+QPointF(8,-7),obj['name'][:24]);count+=int(el>=mask)
        if self.report.get('mode') in ('historical','catalog'):
            if not window_has_horizon:message='No above-horizon samples in this loaded window.'
            elif not window_has_access:message=f'No samples above {mask:g}° mask in this window.'
            else:message=f'{count} above {mask:g}° now in replay · paths: loaded window'
        else:message=f'{count} above {mask:g}° mask · current sample only'
        footer(message)


class TrackingPage(QWidget):
    def __init__(self):
        super().__init__();self.process=None;self.report=None;self.folder=None;self.kind=None;self.follow=False;self.playing=False;self.station=[40.8939,-83.8917,0.,10.]
        root=QVBoxLayout(self);root.setContentsMargins(18,10,18,10);root.setSpacing(7)
        root.addWidget(text('Satellite visualization','headline'));root.addWidget(text('2D ground tracks · interactive 3D Earth · UTC playback and current-time estimates','muted'))
        content=QHBoxLayout();content.setSpacing(8);root.addLayout(content,1);side,sl=panel();side.setFixedWidth(242);content.addWidget(side)
        sl.addWidget(text('01 / ORBITAL DATA','eyebrow'));self.mode=QComboBox();self.mode.addItems(['Historical ISS','Catalog replay','Current UTC']);sl.addWidget(self.mode)
        self.objects=QListWidget();self.objects.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection);self.objects.setFixedHeight(78);sl.addWidget(self.objects)
        sl.addWidget(btn('Reload local catalog',self.reload));self.start=QLineEdit('2014-01-23T06:20:00+00:00');self.start.setPlaceholderText('ISO UTC start');sl.addWidget(self.start)
        self.hours=QComboBox();self.hours.addItems(['1','2','4','6']);self.hours.setCurrentText('2');row=QHBoxLayout();row.addWidget(text('Window (h)','muted'));row.addWidget(self.hours);sl.addLayout(row)
        self.build=btn('Build tracks',self.build_tracks,True);sl.addWidget(self.build);self.sync=btn('Sync & track online',self.sync_data);sl.addWidget(self.sync)
        sl.addWidget(btn('Ground station…',self.configure_station));self.cancel=btn('Cancel tracking job',self.cancel_job);self.cancel.setEnabled(False);sl.addWidget(self.cancel)
        self.note=text('Historical example; no network request.','muted');self.note.setMaximumHeight(58);sl.addWidget(self.note);sl.addStretch();sl.addWidget(BrandArtwork('tracking'),0,Qt.AlignmentFlag.AlignHCenter)
        right,rl=panel();content.addWidget(right,1);row=QHBoxLayout();row.addWidget(text('02 / VISUALIZATION STUDIO','eyebrow'));row.addStretch();self.focus=QComboBox();self.focus.setMaximumWidth(185);self.focus.addItem('All objects',None);row.addWidget(self.focus);row.addWidget(btn('Reset view',self.reset_view));rl.addLayout(row)
        self.tabs=QTabWidget();self.map=OrbitCanvas();self.globe=OrbitCanvas(True);self.tabs.addTab(self.map,'2D map');self.tabs.addTab(self.globe,'3D globe');self.sky=SkyCanvas();self.tabs.addTab(self.sky,'Skyplot')
        self.table=QTableWidget();self.table.setColumnCount(9);self.table.setHorizontalHeaderLabels(['Object','Latitude °','Longitude °','Height km','Speed km/s','Azimuth °','Elevation °','Range km','Epoch UTC']);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive);self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);self.tabs.addTab(self.table,'Data');rl.addWidget(self.tabs,1)
        layerbar=QHBoxLayout();self.layer=QComboBox();self.layer.addItems(['NASA Blue Marble HD','Political map','Daily satellite imagery']);self.layer.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);layerbar.addWidget(self.layer,1);self.imagery=btn('Fetch NASA image…',self.fetch_daily);layerbar.addWidget(self.imagery);rl.addLayout(layerbar);self.daily_path=None;self.daily_date=None;self.layer.currentIndexChanged.connect(self.change_layer)
        self.clock=text('UTC —','numeric');rl.addWidget(self.clock);self.slider=QSlider(Qt.Orientation.Horizontal);self.slider.setRange(0,0);rl.addWidget(self.slider);self.slider.valueChanged.connect(self.render_index)
        bar=QHBoxLayout();self.play=btn('Play',self.toggle_play);bar.addWidget(self.play);bar.addWidget(btn('Start',lambda:self.slider.setValue(0)));self.speed=QComboBox();self.speed.addItems(['1×','10×','60×','120×']);self.speed.setCurrentText('60×');bar.addWidget(self.speed);self.live=btn('Follow UTC',self.toggle_live);bar.addWidget(self.live);bar.addStretch();rl.addLayout(bar);bar=QHBoxLayout();bar.addStretch();self.trails=btn('Hide tracks',self.toggle_tracks);bar.addWidget(self.trails);self.foot=btn('Footprint',self.toggle_footprint);bar.addWidget(self.foot);rl.addLayout(bar)
        self.timer=QTimer(self);self.timer.setInterval(250);self.timer.timeout.connect(self.tick);self.timer.start();self.accum=0.;self.mode.currentIndexChanged.connect(self.mode_changed);self.focus.currentIndexChanged.connect(self.focus_changed);self.reload();self.mode_changed()
    def clear_tracks(self):
        self.playing=self.follow=False;self.play.setText('Play');self.live.setText('Follow UTC');self.report=None;self.map.set_report(None);self.globe.set_report(None);self.sky.report=None;self.sky.update();self.table.setRowCount(0);self.clock.setText('UTC —');self.slider.setRange(0,0);self.focus.clear();self.focus.addItem('All objects',None)
    def mode_changed(self,*_):
        self.clear_tracks();m=self.mode.currentIndex();self.objects.setEnabled(m!=0);self.start.setEnabled(m!=2);self.start.setVisible(m!=2);self.note.setText(['Historical ISS · January 2014','Select up to 8 objects and an explicit UTC time.','Cached GP elements only · age guard 7 days.'][m])
    def reload(self):
        ids={i.data(Qt.ItemDataRole.UserRole) for i in self.objects.selectedItems()};self.objects.clear()
        try:
            for r in Catalog(ROOT/'data/catalog.sqlite3').records(latest=True):
                i=QListWidgetItem(f'{r.name} · {r.catalog_id}');i.setData(Qt.ItemDataRole.UserRole,r.catalog_id);i.setToolTip(f'Epoch {r.epoch.isoformat()}\nSource: {r.source}');self.objects.addItem(i);i.setSelected(r.catalog_id in ids or (not ids and r.catalog_id==25544))
        except Exception as e:self.note.setText(str(e))
    def launch(self,args,kind):
        if self.process is not None:return
        self.kind=kind;self.process=QProcess(self);self.process.setWorkingDirectory(str(ROOT));self.process.setProgram(sys.executable);self.process.setArguments(['-X','utf8','-u',*args]);self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels);self.buffer='';self.process.readyReadStandardOutput.connect(self.read_output);self.process.finished.connect(self.finished);self.process.errorOccurred.connect(self.process_error);self.mode.setEnabled(False);self.objects.setEnabled(False);self.build.setEnabled(False);self.sync.setEnabled(False);self.imagery.setEnabled(False);self.cancel.setEnabled(True);self.process.start()
    def read_output(self):
        if self.process:self.buffer+=bytes(self.process.readAllStandardOutput()).decode('utf8',errors='replace')
    def process_error(self,error):
        if self.process and error==QProcess.ProcessError.FailedToStart:self.finish_cleanup();self.note.setText('Could not launch project interpreter.')
    def finish_cleanup(self):
        if self.process:self.process.deleteLater();self.process=None
        self.mode.setEnabled(True);self.objects.setEnabled(self.mode.currentIndex()!=0);self.build.setEnabled(True);self.sync.setEnabled(True);self.imagery.setEnabled(True);self.cancel.setEnabled(False)
    def cancel_job(self):
        if self.process:self.process.kill()
    def configure_station(self):
        if self.process is not None:return
        values=[]
        for label,old,low,high in zip(('Latitude °','Longitude °','Height m','Elevation mask °'),self.station,(-90,-180,-500,0),(90,180,10000,89.9)):
            value,ok=QInputDialog.getDouble(self,'Ground station',label,old,low,high,4)
            if not ok:return
            values.append(value)
        self.station=values;self.note.setText('Station changed. Build tracks to apply new settings.')
    def sync_data(self):
        from PyQt6.QtWidgets import QInputDialog
        cid,ok=QInputDialog.getInt(self,'CelesTrak sync','Public NORAD catalog ID',25544,1,999999999)
        if ok:
            self.clear_tracks();self.sync_id=cid;self.note.setText('Fetching public GP data once; no automatic retry.');self.launch(['catalog_demo.py','--catalog-only','--fetch',str(cid)],'sync')
    def fetch_daily(self):
        if self.process is not None:return
        from earth_imagery import imagery_url
        day,ok=QInputDialog.getText(self,'NASA Earth imagery','UTC date (YYYY-MM-DD); daily composite, not live video',(QLineEdit.EchoMode.Normal),(datetime.now(timezone.utc).date()-timedelta(days=1)).isoformat())
        if not ok:return
        try:imagery_url(day)
        except Exception as e:self.note.setText(str(e));return
        self.pending_date=day;self.note.setText('Requesting daily NASA/NOAA VIIRS imagery…');self.launch(['earth_imagery.py',day],'imagery')
    def change_layer(self,index):
        if index==2 and self.daily_path is None:
            self.layer.blockSignals(True);self.layer.setCurrentIndex(0);self.layer.blockSignals(False);self.note.setText('Fetch a dated NASA image first.');return
        if index==0:path,source=ROOT/'assets/maps/blue_marble.jpg','NASA Blue Marble · historical composite'
        elif index==1:path,source=ROOT/'assets/maps/tracking_earth.png','Natural Earth · 1:110m'
        else:path,source=self.daily_path,'NASA GIBS / VIIRS · requested '+self.daily_date+' · gaps possible'
        try:
            for c in (self.map,self.globe):c.set_layer(path,source)
        except Exception as e:self.note.setText(str(e))
    def build_tracks(self):
        if self.process is not None:return
        self.clear_tracks();m=('historical','catalog','now')[self.mode.currentIndex()];ids=[i.data(Qt.ItemDataRole.UserRole) for i in self.objects.selectedItems()]
        if m!='historical' and not 1<=len(ids)<=MAX_OBJECTS:self.note.setText('Select 1–8 catalog objects.');return
        self.folder=ROOT/'output/tracking'/uuid.uuid4().hex;args=['tracking_demo.py','--mode',m,'--hours',self.hours.currentText(),'--output',str(self.folder)]
        if m!='historical':args+=['--ids',*map(str,ids)]
        if m in ('historical','catalog'):args+=['--start',self.start.text()]
        args += [x for k,v in zip(('--lat','--lon','--height-m','--mask'),self.station) for x in (k,str(v))]
        self.playing=self.follow=False;self.play.setText('Play');self.live.setText('Follow UTC');self.report=None;self.map.set_report(None);self.globe.set_report(None);self.sky.report=None;self.sky.update();self.table.setRowCount(0);self.clock.setText('UTC —');self.slider.setRange(0,0);self.note.setText('Computing SGP4 samples…');self.launch(args,'track')
    def finished(self,code,status):
        self.read_output();kind=self.kind;msg=self.buffer.strip();self.finish_cleanup()
        if code!=0 or status!=QProcess.ExitStatus.NormalExit:self.note.setText((msg.splitlines()[-1] if msg else 'Job cancelled or failed.')[:230]);self.note.setToolTip(msg);return
        if kind=='imagery':
            self.daily_date=self.pending_date;self.daily_path=ROOT/'data/earth_imagery'/f'viirs-{self.daily_date}.png';self.layer.blockSignals(True);self.layer.setCurrentIndex(2);self.layer.blockSignals(False);self.change_layer(2);self.note.setText('Daily imagery loaded; data gaps/clouds possible.');return
        if kind=='sync':
            self.reload();self.mode.setCurrentIndex(2)
            for n in range(self.objects.count()):
                item=self.objects.item(n);item.setSelected(item.data(Qt.ItemDataRole.UserRole)==self.sync_id)
            self.build_tracks();return
        try:
            self.report=json.loads((self.folder/'track.json').read_text(encoding='utf8'));self.map.set_report(self.report);self.globe.set_report(self.report);self.sky.report=self.report;self.sky.index=0;self.focus.clear();self.focus.addItem('All objects',None)
            for o in self.report['objects']:self.focus.addItem(o['name'],o['id'])
            self.slider.setRange(0,len(self.report['objects'][0]['rows'])-1);self.slider.setValue(0);self.render_index(0);self.note.setText(f"{len(self.report['objects'])} objects · 10 s samples · {self.report['mode']} · CSV saved")
            if self.report['mode']=='now':self.toggle_live()
        except Exception as e:self.note.setText('Report unavailable: '+str(e))
    def focus_changed(self,*_):
        for c in (self.map,self.globe,self.sky):c.selected=self.focus.currentData();c.update()
    def reset_view(self):self.map.reset();self.globe.reset()
    def toggle_tracks(self):
        v=not self.map.show_tracks;self.map.show_tracks=self.globe.show_tracks=v;self.trails.setText('Hide tracks' if v else 'Show tracks');self.map.update();self.globe.update()
    def toggle_footprint(self):
        value=not self.map.show_footprint;self.map.show_footprint=self.globe.show_footprint=value;self.foot.setText('Hide footprint' if value else 'Footprint');self.map.update();self.globe.update()
    def toggle_play(self):
        if not self.report:return
        self.follow=False;self.live.setText('Follow UTC');self.playing=not self.playing;self.accum=0.;self.play.setText('Pause' if self.playing else 'Play')
    def toggle_live(self):
        if not self.report or self.report['mode']!='now':self.note.setText('Follow UTC is available only for Current UTC tracks.');return
        self.playing=False;self.play.setText('Play');self.follow=not self.follow;self.live.setText('Stop following' if self.follow else 'Follow UTC');self.tick()
    def tick(self):
        if not self.report or not self.isVisible():return
        if self.follow:
            try:i=sample_index(parse_time(self.report['start']),datetime.now(timezone.utc),self.slider.maximum()+1,self.report['step_s']);self.slider.setValue(i)
            except ValueError:self.clear_tracks();self.note.setText('Current UTC outside cached window. Build tracks again.')
        elif self.playing:
            self.accum+=int(self.speed.currentText().rstrip('×'))*.25/self.report['step_s'];n=int(self.accum);self.accum-=n
            if n:self.slider.setValue(min(self.slider.maximum(),self.slider.value()+n))
            if self.slider.value()==self.slider.maximum():self.playing=False;self.play.setText('Play')
    def render_index(self,i):
        if not self.report:return
        self.map.set_index(i);self.globe.set_index(i);self.sky.index=i;self.sky.update();t=parse_time(self.report['start'])+timedelta(seconds=i*self.report['step_s']);mask=self.report.get('station',{}).get('mask',0);visible_count=sum(len(o['rows'][i])>=10 and o['rows'][i][8]>=mask for o in self.report['objects']);self.clock.setText(f"{t:%Y-%m-%d %H:%M:%S} UTC  ·  {self.report['mode']}  ·  {visible_count} above mask  ·  10 s samples")
        self.table.setRowCount(len(self.report['objects']))
        for n,o in enumerate(self.report['objects']):
            r=o['rows'][i]
            for j,v in enumerate([o['name'],f'{r[1]:.5f}',f'{r[0]:.5f}',f'{r[2]:.2f}',f'{r[3]:.4f}',*([f'{x:.2f}' for x in r[7:10]] if len(r)>=10 else ['—']*3),o['epoch']]):
                item=QTableWidgetItem(v);item.setToolTip(f"{v}\nSource: {o['source']}\nReceived: {o['received']}\nWindow max age: {o['age_days']:.2f} d");self.table.setItem(n,j,item)
