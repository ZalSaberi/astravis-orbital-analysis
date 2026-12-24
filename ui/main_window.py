"""Pleiades desktop workspace. Long-running engines execute in an isolated QProcess."""
import json
import math
import random
import sys
import codecs
import re
from pathlib import Path
from PyQt6.QtCore import Qt, QProcess, QTimer, QUrl, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen, QRadialGradient, QDesktopServices, QFont
from PyQt6.QtWidgets import (QApplication,QMainWindow,QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,QTabWidget,QSizePolicy,QLineEdit,QSpinBox,QDoubleSpinBox,QComboBox,QFileDialog,QPlainTextEdit,QTableWidget,QTableWidgetItem,QHeaderView,QProgressBar,QMessageBox,QAbstractItemView)
from PyQt6.QtSvgWidgets import QSvgWidget
from .workspace import ROOT,PAGES,arguments,outputs,report_files,report_path,preview,model_metrics
from .theme import stylesheet
from .charts import views
from .visual_widgets import Banner,ZoomChart,BrandArtwork
from .tracking_page import TrackingPage
from .phase15_display import phase15_state, reference_rows, maximum_discrepancy, PASS, TIMING, READY
from .fonts import setup_fonts,active as font_families
from . import runs
from .overview_identity import creator_card, navigation_area, add_rfp_requirements, recorded_tests
# ASTRAVIS_OVERVIEW_IDENTITY_V1
from PyQt6.QtWidgets import QFormLayout,QInputDialog


def label(text, style='', wrap=False):
    w=QLabel(text); w.setObjectName(style); w.setWordWrap(wrap); w.setTextFormat(Qt.TextFormat.PlainText); return w

def button(text, fn, primary=False):
    w=QPushButton(text.replace('&','&&'));  w.clicked.connect(fn); w.setCursor(Qt.CursorShape.PointingHandCursor)
    if primary: w.setObjectName('primary')
    return w

def panel(style='panel'):
    w=QFrame(); w.setObjectName(style); l=QVBoxLayout(w); l.setContentsMargins(12,9,12,9); l.setSpacing(5); return w,l

def hrow():
    l=QHBoxLayout(); l.setSpacing(10); return l

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('ASTRAVIS | Orbital analysis studio'); self.resize(1420,900); self.setMinimumSize(1000,640)
        self.theme='dark'; self.nav={}; self.run_buttons=[]; self.forms={}; self.logs={}; self.process=None; self.cancelled=False; self.active=None; self.expected=[]; self.result_tabs={}; self.chart_controls={}; self.chart_data={}; self.chart_hints={}; self.last_values={}; self.run_folder=None; self.current_roots={}; self.data_tables={}; self.table_filters={}; self.result_labels={}; self.last_action=None; self.side_collapsed=False; self.pred_fields={}; self.nav_titles={}
        host=QWidget(); self.setCentralWidget(host); shell=QHBoxLayout(host); shell.setContentsMargins(0,0,0,0); shell.setSpacing(0)
        side=QFrame(); side.setObjectName('sidebar'); self.side=side; side.setFixedWidth(200); sl=QVBoxLayout(side); sl.setContentsMargins(10,9,10,9); sl.setSpacing(1)
        # ASTRAVIS custom sidebar branding
        from PyQt6.QtGui import QPixmap

        self.brand = QLabel()
        self.brand.setObjectName("sidebarLogo")
        self.brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.brand.setFixedSize(145, 145)
        self.brand.setStyleSheet(
            "background: transparent; border: none; padding: 0px;"
        )
        self.brand.setAccessibleName("ASTRAVIS")
        self.brand.setToolTip("ASTRAVIS | Orbital Analysis Studio")

        logo_pixmap = QPixmap(
            str(ROOT / "assets" / "branding" / "logo_square.png")
        )

        if not logo_pixmap.isNull():
            dpr = max(2.0, self.devicePixelRatioF())
            scaled_logo = logo_pixmap.scaled(
                round(141 * dpr),
                round(141 * dpr),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            scaled_logo.setDevicePixelRatio(dpr)
            self.brand.setPixmap(scaled_logo)
        else:
            self.brand.setText("ASTRAVIS")

        sl.addWidget(
            self.brand, 0,
            Qt.AlignmentFlag.AlignHCenter
        )
        sl.addSpacing(6)

        self.stack=QStackedWidget(); self.index={}
        groups=[('WORKSPACE',[('home','Overview'),('catalog','Satellite catalog'),('orbit','Orbital mechanics'),('tracking','Satellite visualization'),('passes','Pass explorer'),('coverage','Regional coverage'),('emergency','Emergency planner')]),('RESEARCH',[('dynamics','Orbit dynamics'),('sensitivity','Sensitivity lab'),('ml','Machine learning'),('validation','Validation')]),('SYSTEM',[('reports','Reports & exports'),('tests','Diagnostics')])]
        nav_layout = navigation_area(sl)
        for group,items in groups:
            nav_layout.addWidget(label(group,'eyebrow'))
            for k,title in items:
                b=button(title,lambda checked=False,k=k:self.navigate(k)); b.setObjectName('nav'); b.setCheckable(True); nav_layout.addWidget(b); self.nav[k]=b; self.nav_titles[k]=title; b.setToolTip(title)
            nav_layout.addSpacing(5)
        nav_layout.addStretch(); self.creator_info = creator_card('v0.16.1'); sl.addWidget(self.creator_info); shell.addWidget(side)
        main=QVBoxLayout(); main.setSpacing(0); shell.addLayout(main,1)
        top=QFrame(); top.setObjectName('topbar'); tl=QHBoxLayout(top); tl.setContentsMargins(18,7,18,7)
        tl.addWidget(button('☰',self.toggle_sidebar)); self.crumb=label('Workspace / Overview','muted'); self.crumb.setMinimumWidth(0); self.crumb.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred); tl.addWidget(self.crumb,1); tl.addStretch(); self.status=label('Ready • Offline workspace','status'); tl.addWidget(self.status)
        self.stop=button('Cancel job',self.cancel); self.stop.setEnabled(False); tl.addWidget(self.stop)
        tl.addWidget(button('Switch theme',self.toggle_theme)); main.addWidget(top)
        self.progress=QProgressBar(); self.progress.setTextVisible(False); self.progress.hide(); main.addWidget(self.progress); main.addWidget(self.stack,1)
        self.add_page('home',self.home())
        for key in PAGES: self.add_page(key,self.module(key))
        self.tracking=TrackingPage(); self.add_page('tracking',self.tracking)
        self.add_page('reports',self.reports()); self.apply_theme(); self.navigate('home')
    def apply_theme(self):
        QApplication.instance().setStyleSheet(stylesheet(self.theme))
        for artwork in self.findChildren(BrandArtwork): artwork.set_theme(self.theme)
    def toggle_theme(self):
        self.theme='light' if self.theme=='dark' else 'dark'; self.apply_theme()
        for key in self.chart_controls: self.refresh_charts(key)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'side'): self.side.setFixedWidth(0 if self.side_collapsed else (185 if self.width()<1250 else 210))
    def toggle_sidebar(self):
        self.side_collapsed=not self.side_collapsed; self.side.setVisible(not self.side_collapsed); self.side.setFixedWidth(185 if self.width()<1250 else 210)
    def add_page(self,key,w):
        self.index[key]=self.stack.addWidget(w)
    def navigate(self,key):
        self.stack.setCurrentIndex(self.index[key]); self.crumb.setText('Workspace / '+self.nav[key].text().replace('&&','&'))
        for k,b in self.nav.items(): b.setChecked(k==key)
        if key=='home': self.refresh_home()
        if key=='reports': self.refresh_reports()
        if key=='tracking' and self.tracking.process is None: self.tracking.reload()
        if key=='catalog': self.refresh_gp()
        if key in self.chart_controls: self.refresh_charts(key)
    def base(self,title,desc):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(18,12,18,12); l.setSpacing(8); l.addWidget(label(title,'headline')); l.addWidget(label(desc,'muted',True)); return w,l
    def home(self):
        w,l=self.base('Mission overview','An integrated research workspace for historical and synthetic geometric orbital analysis.')
        hero=Banner(); self.hero=hero; l.addWidget(hero,3)
        self.cards=[]; row=hrow()
        for name,value,desc in [('ANALYSIS CAPACITY','100','Synthetic stress test; RFP: 50'),('ANALYSIS WINDOW','7 days','Configurable duration'),('SOFTWARE QUALITY','—','Last recorded test results'),('SCIENTIFIC VALIDATION','Pending','Submitted reference evidence')]:
            p,pl=panel(); pl.addWidget(label(name,'eyebrow')); val=label(value,'metric'); pl.addWidget(val); pl.addWidget(label(desc,'muted',True)); pl.setAlignment(Qt.AlignmentFlag.AlignTop); self.cards.append(val); row.addWidget(p,1)
        l.addLayout(row)
        bottom=hrow(); p,pl=panel(); pl.addWidget(label('Model comparison','section')); pl.addWidget(label('MAE • percentage points • lower is better','muted')); self.model_rows=[]
        for name in ('Mean baseline','Linear regression','Random forest'):
            r=hrow(); r.addWidget(label(name)); r.addStretch(); v=label('—','status'); r.addWidget(v); pl.addLayout(r); bar=QProgressBar(); bar.setRange(0,1000); bar.setTextVisible(False); pl.addWidget(bar); self.model_rows.append((v,bar))
        bottom.addWidget(p,1)
        p,pl=panel(); pl.addWidget(label('Simulation performance','section')); self.bench_labels=[]
        for t in ('Real 50 / 24 h · max runtime','Max reference timing difference'):
            r=hrow(); r.addWidget(label(t,'muted',True)); r.addStretch(); value=label('—','numeric'); r.addWidget(value); self.bench_labels.append(value); pl.addLayout(r)
        self.phase15_note=label('Phase 15 evidence pending','muted',True); pl.addWidget(self.phase15_note); pl.addStretch(1); add_rfp_requirements(pl)
        self.rfp_note=next((x for x in p.findChildren(QLabel) if x.text().startswith('Targets only')),None)
        if self.rfp_note is not None: self.rfp_note.setText('RFP targets · final approval is external.')
        bottom.addWidget(p,1); l.addLayout(bottom,2); return w
    def refresh_home(self):
        metrics=model_metrics(); quality,detail=recorded_tests(ROOT); self.cards[2].setText(quality); self.cards[2].setToolTip(detail)
        evidence, detail=phase15_state(ROOT)
        self.bench_labels[0].setText('—'); self.bench_labels[1].setText('—')
        if evidence:
            b=evidence['benchmark']; worst=maximum_discrepancy(evidence)
            if b['status']==TIMING: self.bench_labels[0].setText(f"{b['max_seconds']:.6f} s")
            if worst is not None: self.bench_labels[1].setText(f'{worst:.6f} s')
            refs=evidence['references']; n=sum(r['status']==PASS for r in refs.values())
            self.cards[3].setText(f'{n}/2 pass'); self.cards[3].setToolTip(evidence['status']+' · not formal acceptance')
            if evidence['status']==READY:
                self.phase15_note.setText(f"50 real objects · 100 cases · {refs['STK']['matched']} matched per reference")
            else: self.phase15_note.setText('Phase 15 · '+evidence['status'].replace('_',' ').lower())
            self.phase15_note.setToolTip('Reported on local test PC; geometry only; final approval is external.')
        else:
            self.cards[3].setText('Pending'); self.cards[3].setToolTip(detail)
            self.phase15_note.setText('Phase 15 evidence unavailable · run audit'); self.phase15_note.setToolTip(detail)
        scale=max([x[1] for x in metrics]+[1])
        for i,(val,bar) in enumerate(self.model_rows):
            val.setText(f'{metrics[i][1]:.3f} pp' if metrics else '—'); bar.setValue(round(1000*metrics[i][1]/scale) if metrics else 0)
    def module(self,key):
        title,desc,fields,actions=PAGES[key]; w,l=self.base(title,desc)
        content=hrow(); l.addLayout(content,1)
        p,pl=panel(); p.setMinimumWidth(270); p.setMaximumWidth(330); pl.addWidget(label('01 / SCENARIO','eyebrow')); pl.addWidget(label('Configuration','section'))
        form=QGridLayout(); form.setHorizontalSpacing(8); form.setVerticalSpacing(4); self.forms[key]={}; advanced=QWidget(); adv=QGridLayout(advanced); adv.setContentsMargins(0,0,0,0); adv.setSpacing(4); advanced_count=0; basic_count=0
        for i,(name,title,default,low,high) in enumerate(fields):
            group=QVBoxLayout(); group.setSpacing(2); group.addWidget(label({'start':'Start UTC','file':'Elements file','height':'Height (m)','record':'Record index','id':'Catalog ID'}.get(name,title),'muted',True))
            if isinstance(low,tuple): field=QComboBox(); field.addItems(list(low)); field.setCurrentText(default)
            elif isinstance(default,int): field=QSpinBox(); field.setRange(low,high); field.setValue(default)
            elif isinstance(default,float): field=QDoubleSpinBox(); field.setDecimals(5 if name in ('lat','lon','south','north','east','west') else 2); field.setRange(low,high); field.setValue(default)
            else: field=QLineEdit(default); field.setPlaceholderText('Optional' if name!='start' else 'ISO UTC timestamp')
            field.setMinimumWidth(0); field.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            self.forms[key][name]=field
            if low=='file':
                r=hrow(); r.setSpacing(4); r.addWidget(field,1); r.addWidget(button('Browse',lambda checked=False,f=field:self.browse(f))); group.addLayout(r)
            else: group.addWidget(field)
            if key=='passes' and name in ('runs','height','file','start'):
                if name in ('file','start'): adv.addLayout(group,1 if name=='file' else 2,0,1,2)
                else: adv.addLayout(group,0,advanced_count); advanced_count+=1
            elif key=='emergency' and name in ('file','start','height'):
                adv.addLayout(group,{'height':0,'file':1,'start':2}[name],0,1,2)
            elif key=='coverage' and name in ('file','start','days','mask'):
                if name in ('file','start'): adv.addLayout(group,1 if name=='file' else 2,0,1,2)
                else: adv.addLayout(group,0,advanced_count); advanced_count+=1
            elif key=='orbit' and name=='start': adv.addLayout(group,0,0,1,2); advanced_count+=1
            elif key=='catalog' and name=='file': form.addLayout(group,1,0,1,2)
            else: form.addLayout(group,basic_count//2,basic_count%2); basic_count+=1
        form.setColumnStretch(0,1); form.setColumnStretch(1,1)
        if key=='orbit': pl.addWidget(label('ID 0 uses historical ISS. Select catalog record from Records.','muted',True))
        if key=='ml': pl.addWidget(label('Training Lab · regenerate only when needed.','muted',True))
        if not fields: pl.addWidget(label('Phase 15 evidence is read locally; legacy experiments remain separate.' if key=='validation' else 'Uses the existing offline workflow.','muted',True))
        pl.addLayout(form)
        if adv.count():
            advanced.hide(); expand=button('Advanced settings ▾',lambda checked=False:None); expand.setCheckable(True); expand.toggled.connect(advanced.setVisible); pl.addWidget(expand); pl.addWidget(advanced)
        for i,(title,action) in enumerate(actions):
            b=button(title,lambda checked=False,k=key,a=action:self.run(k,a),i==0); self.run_buttons.append(b); pl.addWidget(b)
        pl.addStretch(1); pl.addWidget(BrandArtwork(key),0,Qt.AlignmentFlag.AlignHCenter); content.addWidget(p,0)
        p,pl=panel(); r=hrow(); r.addWidget(label('02 / ANALYSIS STUDIO','eyebrow'));  r.addStretch(); r.addWidget(button('Reports',lambda:self.navigate('reports'))); pl.addLayout(r)
        tabs=QTabWidget(); self.result_tabs[key]=tabs; pl.addWidget(tabs,1)
        chartpage=QWidget(); cl=QVBoxLayout(chartpage); cl.setContentsMargins(4,5,4,4); cl.setSpacing(6)
        r=hrow(); select=QComboBox(); select.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed); r.addWidget(select,1); r.addWidget(button('Refresh',lambda checked=False,k=key:self.refresh_charts(k))); r.addWidget(button('SVG',lambda checked=False,k=key:self.export_chart(k))); cl.addLayout(r)
        hint=label('Run an analysis to generate charts.','muted',True); cl.addWidget(hint); self.chart_hints[key]=hint
        chart=ZoomChart(); chart.setMinimumSize(0,0); chart.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored); cl.addWidget(chart,1)
        self.chart_controls[key]=(select,chart); select.currentIndexChanged.connect(lambda i,k=key:self.show_chart(k,i))
        tabs.addTab(chartpage,'Model performance' if key=='ml' else 'Visual results')
        log=QPlainTextEdit(); log.setReadOnly(True); log.setMinimumHeight(0); log.document().setMaximumBlockCount(4000); log.setPlaceholderText('Run an analysis to see live output here.'); self.logs[key]=log; tabs.addTab(log,'Execution log')
        if key in ('catalog','orbit','passes','coverage','dynamics','sensitivity','validation','emergency'):
            tablepage=QWidget(); tablelayout=QVBoxLayout(tablepage); tablelayout.setContentsMargins(4,4,4,4)
            if key=='catalog': tablelayout.addWidget(button('Analyze selected record',self.analyze_selected_catalog,True))
            if key=='validation':
                tablelayout.addWidget(button('Legacy CSV comparison',self.compare_reference)); self.validation_selector=QComboBox(); self.validation_selector.addItems(['Phase 15 · reference overview','Phase 15 · STK matched windows','Phase 15 · Orekit matched windows','Legacy · reference overview','Legacy · STK matched windows','Legacy · Orekit matched windows','Internal self-check windows']); tablelayout.addWidget(self.validation_selector); self.validation_selector.currentTextChanged.connect(lambda *_:self.refresh_charts('validation'))
            summary=label('No results yet','muted',True); tablelayout.addWidget(summary); self.result_labels[key]=summary
            filt=QLineEdit(); filt.setPlaceholderText('Filter displayed rows'); tablelayout.addWidget(filt); self.table_filters[key]=filt
            table=QTableWidget(); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); table.setAlternatingRowColors(True); table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); table.setSortingEnabled(True); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive); tablelayout.addWidget(table,1); self.data_tables[key]=table
            filt.textChanged.connect(lambda text,k=key:self.filter_table(k,text)); tabs.addTab(tablepage,'Records' if key=='catalog' else 'Data & details')
            if key=='catalog':
                center=QWidget(); centerl=QVBoxLayout(center); centerl.setContentsMargins(6,6,6,6)
                centerl.addWidget(label('Online Data Center','section'))
                centerl.addWidget(label('Public GP elements · manual requests · global two-hour cooldown. Geometry is not service availability.','muted',True))
                row=hrow(); self.gp_group=QComboBox()
                from celestrak import GROUPS
                for code,title in GROUPS.items(): self.gp_group.addItem(title,code)
                row.addWidget(self.gp_group,1)
                sync=button('Sync group',lambda:self.run('catalog','gp_group'),True); row.addWidget(sync); self.run_buttons.append(sync); centerl.addLayout(row)
                row=hrow(); self.gp_id=QSpinBox(); self.gp_id.setRange(1,999999999); self.gp_id.setValue(25544); row.addWidget(self.gp_id,1)
                sync=button('Sync ID',lambda:self.run('catalog','gp_id')); row.addWidget(sync); self.run_buttons.append(sync); centerl.addLayout(row)
                row=hrow(); row.addWidget(button('Refresh status',self.refresh_gp)); recover=button('Review failed request…',self.review_gp); row.addWidget(recover); self.run_buttons.append(recover); centerl.addLayout(row)
                self.gp_status=label('—','muted',True); centerl.addWidget(self.gp_status)
                self.gp_table=QTableWidget(); self.gp_table.setColumnCount(6); self.gp_table.setHorizontalHeaderLabels(['NORAD ID','Name','Epoch UTC','Age (days)','Format','LEO proxy']); self.gp_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.gp_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection); self.gp_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.gp_table.setAlternatingRowColors(True); centerl.addWidget(self.gp_table,1)
                row=hrow(); self.gp_days=QSpinBox(); self.gp_days.setRange(1,7); row.addWidget(label('Days','muted')); row.addWidget(self.gp_days); row.addWidget(button('Pass Explorer',lambda:self.gp_to_passes(),True),1); row.addWidget(button('Regional coverage',lambda:self.gp_to_passes(target='coverage')),1); centerl.addLayout(row)
                centerl.addWidget(button('Emergency planner',lambda:self.gp_to_passes(target='emergency')))
                tabs.addTab(center,'Online Data Center'); tabs.currentChanged.connect(lambda i: self.refresh_gp() if i==3 else None); tabs.setCurrentIndex(3)
        if key=='ml':
            pred=QWidget(); predl=QVBoxLayout(pred); predl.setContentsMargins(6,6,6,6); predl.addWidget(label('Prediction Studio','headline')); predl.addWidget(label('Experimental estimate · 24 h · 3 planes · fixed historical longitude and epoch.','muted',True))
            grid=QGridLayout()
            for i,(name,title,default,lo,hi) in enumerate([('altitude','Altitude (km)',600.,450,750),('inclination','Inclination (deg)',55.,40,70),('latitude','Station latitude (deg)',36.,-60,60),('phase','Relative phase',.5,0,1),('count','Satellites','12',('6','9','12','15','18'),None),('mask','Elevation mask (deg)','10',('5','10','20'),None)]):
                field=QComboBox() if isinstance(lo,tuple) else QDoubleSpinBox()
                if isinstance(lo,tuple): field.addItems(lo); field.setCurrentText(default)
                else: field.setRange(lo,hi); field.setDecimals(2); field.setValue(default)
                self.pred_fields[name]=field; grid.addWidget(label(title,'muted'),i//2*2,i%2); grid.addWidget(field,i//2*2+1,i%2)
            predl.addLayout(grid); row=hrow()
            for title,action in [('Estimate coverage','predict'),('Compare with SGP4','predict_physics')]:
                b=button(title,lambda checked=False,a=action:self.run('ml',a),action=='predict'); row.addWidget(b); self.run_buttons.append(b)
            predl.addLayout(row); self.pred_cards=[]; resultrow=hrow()
            for title in ('ML estimated coverage','SGP4 simulated coverage'):
                card,cardl=panel(); cardl.addWidget(label(title,'muted',True)); val=label('—','metric'); cardl.addWidget(val); bar=QProgressBar(); bar.setRange(0,1000); bar.setTextVisible(False); cardl.addWidget(bar); resultrow.addWidget(card,1); self.pred_cards.append((val,bar))
            predl.addLayout(resultrow); self.pred_result=label('Run an estimate using the verified full dataset. No re-simulation is needed.','muted',True); predl.addWidget(self.pred_result);
            for field in self.pred_fields.values():
                signal=field.currentTextChanged if isinstance(field,QComboBox) else field.valueChanged
                signal.connect(lambda *a:self.clear_prediction())
            predl.addStretch(); tabs.addTab(pred,'Prediction Studio'); tabs.setCurrentWidget(pred)
        if key=='tests': tabs.setCurrentIndex(1)
        for field in self.forms[key].values():
            signal=field.currentTextChanged if isinstance(field,QComboBox) else field.valueChanged if isinstance(field,(QSpinBox,QDoubleSpinBox)) else field.editingFinished
            signal.connect(lambda *args,k=key:self.form_changed(k))
        content.addWidget(p,3); return w
    def refresh_gp(self):
        from catalog import Catalog
        from data_center import inventory
        try:
            info=inventory(Catalog(ROOT/'data/catalog.sqlite3')); st=info['fetch']; wait=round(st['wait_seconds']/60,1)
            self.gp_status.setText(f"Objects: {info['objects']} | Fresh: {info['fresh']} | Fresh LEO proxy: {info['fresh_leo']}\nGP: {st['state']} | Wait: {wait} min | {st['detail'] or 'No request yet'}")
            self.gp_table.setRowCount(len(info['satellites']))
            for i,r in enumerate(info['satellites']):
                for j,v in enumerate((r['id'],r['name'],r['epoch'],f"{r['age_days']:.2f}",r['format'],'Yes' if r['leo_proxy'] else 'No')):
                    item=QTableWidgetItem(str(v)); item.setToolTip(r['source']); self.gp_table.setItem(i,j,item)
        except Exception as exc: self.gp_status.setText(str(exc))
    def review_gp(self):
        if self.process is not None or self.tracking.process is not None:return
        from catalog import Catalog
        from celestrak import acknowledge_failure
        if QMessageBox.question(self,'Review failed request','Confirm all other GP downloads are stopped and you have reviewed the provider error. This does not send a request.')!=QMessageBox.StandardButton.Yes:return
        try: acknowledge_failure(Catalog(ROOT/'data/catalog.sqlite3'),confirmed=True)
        except Exception as exc: QMessageBox.warning(self,'Recovery blocked',str(exc))
        self.refresh_gp()
    def gp_to_passes(self, target="passes"):
        if self.process is not None:return
        from catalog import Catalog,utc_now
        from data_center import export_omm
        import uuid
        try:
            ids=[int(self.gp_table.item(i.row(),0).text()) for i in self.gp_table.selectionModel().selectedRows()]; now=utc_now(); days=self.gp_days.value(); path=ROOT/'data/selections'/f'{uuid.uuid4().hex}.json'
            count=export_omm(Catalog(ROOT/'data/catalog.sqlite3'),ids,path,now=now,days=days)
            f=self.forms[target]; f['count'].setValue(count); f['days'].setValue(days); f['file'].setText(str(path)); f['start'].setText(now.isoformat());
            if target=='emergency': f['mode'].setCurrentText('local_file')
            self.navigate(target)
            QMessageBox.information(self,'Catalog selection','Selected OMMs loaded. Set the location or region and run analysis. Advanced settings show the source and UTC start.')
        except Exception as exc: QMessageBox.warning(self,'Selection unavailable',str(exc))
    def clear_prediction(self):
        self.pred_result.setText('Inputs changed. Run a new estimate.')
        for val,bar in self.pred_cards: val.setText('—'); bar.setValue(0)
    def form_changed(self,key):
        if self.process is None: self.refresh_charts(key)
    def refresh_charts(self,key):
        select,chart=self.chart_controls[key]; name=select.currentText(); values=self.values(key)
        root=runs.latest(ROOT,key,values) if key in runs.ISOLATED else ROOT; self.current_roots[key]=root
        data=views(key,values,root=root,light=self.theme=='light') if root else []; self.chart_data[key]=data
        select.blockSignals(True); select.clear(); select.addItems([n for n,_ in data]); select.setEnabled(bool(data))
        if name in [n for n,_ in data]: select.setCurrentText(name)
        select.blockSignals(False); self.show_chart(key,select.currentIndex())
        self.chart_hints[key].setText('Local catalog summary · search does not use the Internet.' if key=='catalog' and data else 'Verified scenario archive · wheel zoom / drag pan / double click reset.' if root and key in runs.ISOLATED else 'Local report · check provenance.' if data else 'No result for this configuration. Run the analysis. Older files remain in Reports.')
        self.refresh_data(key,root,values)
    def fill_table(self,key,headers,rows):
        table=self.data_tables[key]; table.setSortingEnabled(False); table.clear(); table.setColumnCount(len(headers)); table.setHorizontalHeaderLabels(headers); table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,value in enumerate(row):
                item=QTableWidgetItem(str(value)); item.setToolTip(str(value));
                if isinstance(value,(int,float)): item.setData(Qt.ItemDataRole.DisplayRole,value)
                table.setItem(i,j,item)
        table.setSortingEnabled(True); table.resizeColumnsToContents(); self.filter_table(key,self.table_filters[key].text())
    def filter_table(self,key,text):
        table=self.data_tables[key]; q=text.casefold()
        for i in range(table.rowCount()): table.setRowHidden(i,not any(q in table.item(i,j).text().casefold() for j in range(table.columnCount()) if table.item(i,j)))
    def refresh_data(self,key,root,v):
        if key not in self.data_tables: return
        summary=self.result_labels[key]; headers=[]; rows=[]
        try:
            if key=='catalog':
                from catalog import Catalog,utc_now
                c=Catalog(ROOT/'data/catalog.sqlite3'); records=c.records(); q=v.get('search','').casefold(); indexes={}; headers=['Name','NORAD ID','Record','Format','Epoch (UTC)','Age status','Source']
                matched_ids={r.catalog_id for r in c.search(q)}
                for r in records:
                    idx=indexes.get(r.catalog_id,0); indexes[r.catalog_id]=idx+1
                    if r.catalog_id in matched_ids: rows.append([r.name,r.catalog_id,idx,r.format,r.epoch.isoformat(),r.status(utc_now()),r.source])
                summary.setText(f'{len(matched_ids)} matching objects · {len(rows)} matching records · {len(indexes)} total local objects' if rows else 'No matching satellite found in local catalog. Import a file or use Online Data Center.')
            elif key=='validation':
                headers=['Reference','Status','Matched','Max AOS (s)','Max LOS (s)','Duration RMSE (s)','Peak RMSE (deg)']
                selection=self.validation_selector.currentIndex()
                if selection in (0,1,2):
                    evidence, detail=phase15_state(ROOT)
                    if evidence is None: summary.setText('Phase 15 unavailable: '+detail)
                    elif selection==0:
                        rows=reference_rows(evidence)
                        summary.setText(evidence['status']+' · submitted reports / final approval external.')
                    else:
                        provider=('STK','Orekit')[selection-1]
                        if evidence['references'][provider]['status']!=PASS: raise ValueError('Reference is not a recorded numerical pass')
                        _,(headers,rows)=preview('phase15/'+provider.lower()+'_details.csv',ROOT,limit=5000)
                        summary.setText(f'Phase 15 · {provider} saved details · {len(rows)} rows · review evidence in Reports.')
                elif selection==3:
                    from scientific_acceptance import audit
                    evidence=audit(ROOT/'output/validation')
                    for provider,m in evidence['references'].items():
                        rows.append([provider,m['status'],m.get('matched','—'),m.get('aos',{}).get('max_abs_s'),m.get('los',{}).get('max_abs_s'),m.get('duration_error_s',{}).get('rmse'),m.get('peak_error_deg',{}).get('rmse')])
                    summary.setText('Legacy · '+evidence['status']+' · not Phase 15 evidence.')
                else:
                    prefix=('stk','orekit','self_check')[selection-4]
                    _,(headers,rows)=preview('validation/'+prefix+'_details.csv',ROOT,limit=5000)
                    summary.setText(('Internal artificial windows · NOT independent validation' if prefix=='self_check' else 'Legacy external details · not Phase 15')+f' · {len(rows)} rows')
            elif root:
                from .charts import load
                if key=='orbit':
                    m=load('orbit_summary.json',root); headers=['Property','Value']; rows=[[k.replace('_',' '),val] for k,val in m['elements'].items()]; rows += [[f+' '+k.replace('_',' '),val] for f,state in m['states'].items() for k,val in state.items()]; summary.setText(m['name']+' · GP mean elements / frame-labelled states')
                else:
                    names={'emergency':'emergency_sites.csv','passes':f"batch_{v['count']}_{v['days']}d_passes.csv",'coverage':'coverage_region.csv','dynamics':'dynamics_comparison.csv','sensitivity':f"sensitivity_{v['factor']}_{v['hours']}h.csv"}
                    _,(headers,rows)=preview(names[key],root,limit=5000); summary.setText(f'{len(rows)} displayed records (max 5000) · full CSV in Reports')
                    if key=='emergency':
                        m=load('emergency_report.json',root); summary.setText(f"{m['data_kind']} · weighted sample coverage {m['weighted_mean_percent']:.2f}% · simultaneous all samples {m['all_samples_percent']:.2f}% · full windows/gaps in Reports")
                    if key=='coverage':
                        m=load('coverage_report.json',root); summary.setText(f"Weighted mean {m['weighted_mean_percent']:.2f}% · all samples simultaneous {m['all_samples_percent']:.2f}% · {m['samples']} cells")
                    if key=='dynamics':
                        m=load('dynamics_summary.json',root); summary.setText('Energy drift / normalized momentum drift: '+ ' | '.join(f"{k}: {d['relative_energy_drift']:.2e} / {d['normalized_momentum_drift']:.2e}" for k,d in m.items()))
            else: summary.setText('No verified result for current settings.')
        except (OSError,ValueError,KeyError,TypeError) as e: summary.setText('Details unavailable: '+str(e)); headers=[]; rows=[]
        self.fill_table(key,headers,rows)
    def analyze_selected_catalog(self):
        t=self.data_tables['catalog']; r=t.currentRow()
        if r<0: return
        self.forms['orbit']['id'].setValue(int(t.item(r,1).text())); self.forms['orbit']['record'].setValue(int(t.item(r,2).text())); self.navigate('orbit')
    def compare_reference(self):
        path,_=QFileDialog.getOpenFileName(self,'Select sealed STK / Orekit CSV',str(ROOT),'CSV (*.csv)')
        if not path: return
        if self.process is not None: return
        if not Path(path+'.meta.json').exists():
            provider,ok=QInputDialog.getItem(self,'Reference source','Provider',['STK','Orekit'],0,False)
            if not ok: return
            version,ok=QInputDialog.getText(self,'Reference version','Software version')
            if not ok or not version.strip(): return
            note,ok=QInputDialog.getText(self,'Reference provenance','Dataset and settings provenance note')
            if not ok or not note.strip(): return
            if QMessageBox.question(self,'Confirm settings','Confirm that the external software independently computed these windows using the exact frozen scenario?')!=QMessageBox.StandardButton.Yes: return
            try:
                from validation import seal
                seal(ROOT/'output/validation/manifest.json',Path(path),Path(path+'.meta.json'),provider,version,note)
            except (OSError,ValueError,KeyError) as e: QMessageBox.warning(self,'Reference rejected',str(e)); return
        self.reference_path=path; self.run('validation','external_compare')
    def show_chart(self,key,i):
        from .charts import frame
        data=self.chart_data.get(key,[]); _,chart=self.chart_controls[key]
        svg=data[i][1] if 0<=i<len(data) else frame('Awaiting results','No simulated values are displayed before a report is available.','',self.theme=='light')
        from PyQt6.QtCore import QByteArray
        chart.renderer().setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio); chart.load(QByteArray(svg.replace('font-family="Inter"', 'font-family="'+font_families['body']+'"').encode('utf-8'))); chart.renderer().setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio); chart.reset_view(); chart.set_hits(svg)
    def export_chart(self,key):
        select,_=self.chart_controls[key]; i=select.currentIndex(); data=self.chart_data.get(key,[])
        if not 0<=i<len(data): return
        path,_=QFileDialog.getSaveFileName(self,'Export visual result',str(ROOT/'output'/f'{key}_chart.svg'),'SVG (*.svg)')
        if path:
            try:
                target=Path(path); target=target if target.suffix.lower()=='.svg' else target.with_suffix('.svg'); target.write_text(data[i][1],encoding='utf-8')
            except OSError as e: QMessageBox.warning(self,'Export failed',str(e))
    def browse(self,field):
        if self.process is not None: return
        path,_=QFileDialog.getOpenFileName(self,'Select orbital elements',str(ROOT),'Orbital elements (*.tle *.txt *.csv *.json);;All files (*)')
        if path: field.setText(path); field.editingFinished.emit()
    def values(self,key):
        return {k:(f.currentText() if isinstance(f,QComboBox) else f.value() if isinstance(f,(QSpinBox,QDoubleSpinBox)) else f.text().strip()) for k,f in self.forms[key].items()}
    def run(self,key,action):
        if self.process is not None: return
        try:
            v=self.values(key); self.run_folder=None; self.last_action=action
            if action in ('predict','predict_physics'):
                self.clear_prediction(); args=['ml_predict.py']
                for k,field in self.pred_fields.items(): args+=['--'+k,str(field.currentText() if isinstance(field,QComboBox) else field.value())]
                if action=='predict_physics': args+=['--physics']
                self.expected=['ml/full/estimate.json']
            elif action in ('gp_group','gp_id'):
                if self.tracking.process is not None: raise ValueError('Tracking job running. Finish it before syncing.')
                args=['data_center.py','sync-group',self.gp_group.currentData()] if action=='gp_group' else ['data_center.py','sync-id',str(self.gp_id.value())]; self.expected=[]
            elif action=='external_compare': args=['validation_demo.py','compare','--reference',self.reference_path]; self.expected=[]
            else:
                if v.get('file'): v['file']=str(Path(v['file']).resolve())
                args=arguments(action,v); self.expected=outputs(action,v)
            if key in runs.ISOLATED:
                self.run_folder,self.run_digest=runs.create(ROOT,key,v)
                args[0]=str(ROOT/args[0])
        except (ValueError,KeyError,OSError) as e: QMessageBox.warning(self,'Invalid scenario',str(e)); return
        self.active=key; self.pending_values=dict(v); self.result_tabs[key].setCurrentIndex(1); self.cancelled=False; self.logs[key].setPlainText('Running: '+ ' '.join(args)+'\n'); self.decoder=codecs.getincrementaldecoder('utf-8')(errors='replace')
        self.process=QProcess(self); self.process.setWorkingDirectory(str(self.run_folder or ROOT)); self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_log); self.process.finished.connect(self.finished); self.process.errorOccurred.connect(self.process_error)
        for b in self.run_buttons: b.setEnabled(False)
        for f in list(self.forms[key].values())+list(self.pred_fields.values() if key=='ml' else []): f.setEnabled(False)
        self.stop.setEnabled(True); self.status.setText('Running • '+self.nav[key].text()); self.progress.setRange(0,0); self.progress.show(); self.progress_tail=''
        self.process.start(sys.executable,['-X','utf8','-u',*args])
    def read_log(self):
        if self.process:
            from PyQt6.QtGui import QTextCursor
            log=self.logs[self.active]; log.moveCursor(QTextCursor.MoveOperation.End); chunk=self.decoder.decode(bytes(self.process.readAllStandardOutput())); log.insertPlainText(chunk); log.ensureCursorVisible()
            if self.active=='emergency':
                combined=self.progress_tail+chunk; matches=re.findall(r'Analyzed (\d+)/(\d+)',combined); self.progress_tail=combined.rsplit('\n',1)[-1][-80:]
                if matches:
                    done,total=map(int,matches[-1]);self.progress.setRange(0,total);self.progress.setValue(done);self.status.setText(f'Analyzing {done}/{total} sites and cells')
            if self.active=='ml':
                combined=self.progress_tail+chunk; matches=re.findall(r'Simulated (\d+)/(\d+)',combined); self.progress_tail=combined.rsplit('\n',1)[-1][-80:]
                if matches:
                    done,total=map(int,matches[-1]); self.progress.setRange(0,total); self.progress.setValue(done); self.status.setText(f'Simulating {done}/{total}' if done<total else 'Evaluating models…')
    def process_error(self,error):
        if self.process and error==QProcess.ProcessError.FailedToStart:
            self.logs[self.active].appendPlainText(self.process.errorString()); self.cleanup('Could not launch process')
    def finished(self,code,exit_status):
        self.read_log(); self.logs[self.active].insertPlainText(self.decoder.decode(b'',final=True))
        ok=not self.cancelled and code==0 and exit_status==QProcess.ExitStatus.NormalExit
        status='Cancelled' if self.cancelled else 'Completed' if ok else f'Failed • exit {code}'
        self.logs[self.active].appendPlainText('\n'+status)
        if ok and self.expected: self.logs[self.active].appendPlainText('Expected reports: '+', '.join(self.expected))
        key=self.active
        if key=='tests' and self.last_action=='tests':
            try:
                target=ROOT/'output/test-results-current.txt'; target.parent.mkdir(exist_ok=True)
                report=self.logs[key].toPlainText() if not self.cancelled else 'Cancelled — no completed current test result.\n'
                temp=target.with_suffix('.tmp'); temp.write_text(report,encoding='utf-8'); temp.replace(target)
            except OSError as exc: self.logs[key].appendPlainText('Could not save test transcript: '+str(exc))
        if ok and self.run_folder:
            try:
                if runs.signature(key,self.pending_values,ROOT)!=self.run_digest: raise ValueError('Input changed during run.')
                runs.finish(self.run_folder,key,self.pending_values,self.run_digest,self.expected)
            except (OSError,ValueError) as e: ok=False; status='Output rejected'; self.logs[key].appendPlainText(str(e))
        if ok: self.last_values[key]=self.pending_values; self.refresh_charts(key)
        if self.last_action=='external_compare' and not self.cancelled: self.validation_selector.setCurrentIndex(3); self.refresh_charts(key); self.result_tabs[key].setCurrentIndex(2)
        if key=='ml' and self.last_action in ('predict','predict_physics') and ok:
            result=json.loads((ROOT/'output/ml/full/estimate.json').read_text(encoding='utf8')); actual=result['physics_percent']; msg=f"ML estimate: {result['estimated_percent']:.2f}%"+('  |  SGP4: —' if actual is None else f"  |  SGP4: {actual:.2f}%  |  Difference: {result['delta_pp']:+.2f} pp")
            self.pred_result.setText(msg+'\nExperimental approximation; not communication availability.\nFixed longitude: '+str(result['assumptions']['longitude_deg'])+'° | historical UTC: '+result['assumptions']['start_utc']); self.result_tabs[key].setCurrentIndex(2)
            for (val,bar),value in zip(self.pred_cards,(result['estimated_percent'],actual)):
                val.setText('—' if value is None else f'{value:.2f}%'); bar.setValue(0 if value is None else round(value*10))
        if key=='catalog':
            self.refresh_gp()
            if ok: self.result_tabs[key].setCurrentIndex(3 if self.last_action in ('gp_group','gp_id') else 2)
        if key=='ml' and self.last_action in ('ml','ml_reuse') and ok: self.clear_prediction()
        if self.last_action=='external_compare': self.result_tabs[key].setCurrentIndex(2)
        if ok and self.chart_data.get(key) and self.last_action not in ('predict','predict_physics','external_compare','gp_group','gp_id'): self.result_tabs[key].setCurrentIndex(0)
        self.cleanup(status); self.refresh_home(); self.refresh_reports()
    def cleanup(self,status):
        proc=self.process; self.process=None
        if proc: proc.deleteLater()
        for b in self.run_buttons: b.setEnabled(True)
        for f in list(self.forms.get(self.active,{}).values())+list(self.pred_fields.values() if self.active=='ml' else []): f.setEnabled(True)
        self.stop.setEnabled(False); self.progress.hide(); self.status.setText(status)
    def cancel(self):
        if self.process:
            self.cancelled=True; self.process.kill(); self.status.setText('Cancelling…')
    def reports(self):
        w,l=self.base('Reports & exports','Browse local output files. Existing reports may be from earlier runs; check their timestamps and parameters.')
        p,pl=panel(); r=hrow(); self.report_select=QComboBox(); self.report_select.setMinimumWidth(160); self.report_select.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed); self.report_select.currentTextChanged.connect(self.show_report); r.addWidget(self.report_select,1); r.addWidget(button('Refresh',self.refresh_reports)); r.addWidget(button('Open file',self.open_report)); r.addWidget(button('Open folder',self.open_folder)); pl.addLayout(r); self.report_hint=label('','muted',True); pl.addWidget(self.report_hint)
        self.preview_stack=QStackedWidget(); self.preview_text=QPlainTextEdit(); self.preview_text.setReadOnly(True); self.table=QTableWidget(); self.table.setAlternatingRowColors(True); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive); self.svg=QSvgWidget(); self.svg.setMinimumHeight(0); self.svg.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored)
        for item in (self.preview_text,self.table,self.svg): self.preview_stack.addWidget(item)
        pl.addWidget(self.preview_stack,1); pl.addWidget(BrandArtwork('reports'),0,Qt.AlignmentFlag.AlignRight); l.addWidget(p,1); return w
    def refresh_reports(self):
        if not hasattr(self,'report_select'): return
        current=self.report_select.currentText(); files=report_files(); self.report_select.blockSignals(True); self.report_select.clear(); self.report_select.addItems(files)
        if current in files: self.report_select.setCurrentText(current)
        self.report_select.blockSignals(False); self.show_report(self.report_select.currentText())
    def show_report(self,name):
        self.preview_stack.setCurrentIndex(0)
        if not name: self.preview_text.setPlainText('No local reports yet.'); self.report_hint.setText('Run an analysis to generate files.'); return
        try:
            kind,data=preview(name); from datetime import datetime
            self.report_hint.setText('Saved: '+datetime.fromtimestamp(report_path(name).stat().st_mtime).astimezone().isoformat(timespec='seconds')+'  •  '+name)
            if kind=='table':
                head,rows=data; self.table.clear(); self.table.setColumnCount(len(head)); self.table.setHorizontalHeaderLabels(head); self.table.setRowCount(len(rows))
                for i,row in enumerate(rows):
                    for j,val in enumerate(row[:len(head)]): self.table.setItem(i,j,QTableWidgetItem(val))
                self.preview_stack.setCurrentIndex(1); self.report_hint.setText(self.report_hint.text()+'  •  first 200 rows max')
            elif kind=='svg': self.svg.load(str(data)); self.preview_stack.setCurrentIndex(2)
            else: self.preview_text.setPlainText(json.dumps(data,indent=2,ensure_ascii=False))
        except Exception as e: self.preview_text.setPlainText('Preview unavailable: '+str(e))
    def open_report(self):
        name=self.report_select.currentText()
        if name: QDesktopServices.openUrl(QUrl.fromLocalFile(str(report_path(name))))
    def open_folder(self):
        path=ROOT/'output'; path.mkdir(exist_ok=True); QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    def closeEvent(self,event):
        if self.tracking.process is not None:
            ans=QMessageBox.question(self,'Tracking running','Cancel the tracking job and exit?')
            if ans!=QMessageBox.StandardButton.Yes: event.ignore(); return
            proc=self.tracking.process; self.tracking.cancel_job(); proc.waitForFinished(3000)
        if self.process is not None:
            ans=QMessageBox.question(self,'Analysis running','Cancel the current job and exit?')
            if ans!=QMessageBox.StandardButton.Yes: event.ignore(); return
            self.cancel(); self.process.waitForFinished(3000) if self.process else None
        event.accept()


def main():
    app=QApplication(sys.argv); app.setApplicationName('ASTRAVIS'); app.setStyle('Fusion'); families=setup_fonts(app); print('FONT_STATUS:',json.dumps(families),flush=True); window=MainWindow(); window.showMaximized()
    if '--layout-audit' in sys.argv:
        from .layout_audit import audit
        return int(bool(audit(window,app)))
    if '--smoke' in sys.argv:
        def smoke():
            for key in window.index: window.navigate(key)
            window.toggle_theme(); window.toggle_theme(); window.navigate('home'); print('GUI_SMOKE_OK',flush=True); app.quit()
        QTimer.singleShot(100,smoke)
    return app.exec()
