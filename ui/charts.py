"""Local report graphics, no Qt dependency and no fabricated measurements."""
import csv, json, math
from datetime import datetime
from html import escape
from .workspace import ROOT, report_path, outputs, PAGES

COLORS=('#A99AFF','#62E1D2','#FFC28C','#F48BC8','#7CB8FF','#D0DA85')

def num(x):
    n=float(x)
    if not math.isfinite(n): raise ValueError('Non-finite report value')
    return n

def load(name,root):
    p=report_path(name,root)
    if p.stat().st_size>30_000_000: raise ValueError('Report exceeds chart size limit')
    if p.suffix=='.json': return json.loads(p.read_text(encoding='utf-8-sig'))
    if p.suffix=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
    return p.read_text(encoding='utf-8')

def text(x,y,s,size=13,color='#D8D0FF',anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>'

def frame(title,subtitle,body,light=False):
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="720" height="380" viewBox="0 0 720 380">'
         '<rect width="720" height="380" rx="17" fill="#201E50"/>'
         '<g font-family="Inter">'+text(24,33,title,22,'#F5F3FF')+text(24,55,subtitle,12)+body+'</g></svg>')
    if light:
        for a,b in {'#201E50':'#F9F8FF','#F5F3FF':'#252266','#D8D0FF':'#554577','#514A88':'#DAD4EF','#A99AFF':'#6653BF','#62E1D2':'#007F75','#FFC28C':'#A85516','#F48BC8':'#A82C78','#7CB8FF':'#235DAD','#D0DA85':'#687520'}.items(): svg=svg.replace(a,b)
    return svg

def hit(x,y,tip):
    return f'<g data-x="{x:.3f}" data-y="{y:.3f}" data-tip="{escape(str(tip),quote=True)}"/>'

def bars(title,subtitle,items,unit='',light=False):
    if not items: raise ValueError('No values in report')
    vals=[num(v) for _,v in items]; lo=min(0,min(vals)); hi=max(0,max(vals)); span=hi-lo or 1
    ystep=min(45,270/len(items)); x=lambda v: 235+365*(v-lo)/span
    body=''
    for i,((name,_),v) in enumerate(zip(items,vals)):
        y=82+i*ystep; left=min(x(0),x(v)); width=abs(x(v)-x(0)); color=COLORS[i%len(COLORS)]
        body+=text(24,y+15,name,12)+f'<rect x="{left:.2f}" y="{y}" width="{width:.2f}" height="{min(22,ystep*.62):.2f}" rx="4" fill="{color}"/>'+text(696,y+15,f'{v:.2f} {unit}',12,'#F5F3FF','end')+hit(left+width/2,y+min(22,ystep*.62)/2,f'{name}: {v:.4g} {unit}')
    return frame(title,subtitle,body,light)

def xy(title,subtitle,series,xlabel,ylabel,light=False,bounds=None,scatter=False,diagonal=False,break_dateline=False):
    series=[(name,[(num(x),num(y)) for x,y in pts]) for name,pts in series if pts]
    if not series: raise ValueError('No samples in report')
    allp=[p for _,pts in series for p in pts]
    if bounds: xmin,xmax,ymin,ymax=bounds
    else: xmin=min(p[0] for p in allp); xmax=max(p[0] for p in allp); ymin=min(0,min(p[1] for p in allp)); ymax=max(p[1] for p in allp)
    if xmin==xmax: xmax=xmin+1
    if ymin==ymax: ymax=ymin+1
    X=lambda x: 76+610*(x-xmin)/(xmax-xmin); Y=lambda y: 306-216*(y-ymin)/(ymax-ymin)
    body=''
    for i in range(5):
        a=xmin+(xmax-xmin)*i/4; b=ymin+(ymax-ymin)*i/4
        body+=f'<path d="M{X(a):.2f} 90 V306 M76 {Y(b):.2f} H686" stroke="#514A88" stroke-width="0.7"/>'+text(X(a),326,f'{a:.1f}',11,anchor='middle')+text(65,Y(b)+4,f'{b:.1f}',11,anchor='end')
    body+=text(380,350,xlabel,12,anchor='middle')+text(76,80,ylabel,11)
    if diagonal: body+=f'<path d="M{X(xmin)} {Y(xmin)} L{X(xmax)} {Y(xmax)}" stroke="#D8D0FF" stroke-dasharray="5 5"/>'
    for i,(name,pts) in enumerate(series):
        c=COLORS[i%len(COLORS)]
        if scatter:
            body+=''.join(f'<circle cx="{X(x):.2f}" cy="{Y(y):.2f}" r="3.5" fill="{c}" opacity="0.85"/>' for x,y in pts)
        else:
            # Break longitude jumps rather than drawing across the globe.
            cmd=[]; prev=None
            for x,y in pts:
                cmd.append(('M' if prev is None or (break_dateline and abs(x-prev)>180) else 'L')+f'{X(x):.2f} {Y(y):.2f}'); prev=x
            body+=f'<path d="{" ".join(cmd)}" fill="none" stroke="{c}" stroke-width="1.7"/>'
        body+=text(85+i*205,370,name,11,c)
        body+=''.join(hit(X(x),Y(y),f'{name} | {xlabel}: {x:.5g} | {ylabel}: {y:.5g}') for x,y in pts)
    return frame(title,subtitle,body,light)

def case_label(r):
    if r.get('factor') and r.get('value') not in ('',None):
        labels={'altitude_km':('Altitude',' km'),'inclination_deg':('Inclination','°'),'count':('Satellites',''),'phase_fraction':('Phase',''),'mask_deg':('Elevation mask','°')}; title,unit=labels.get(r['factor'],(r['factor'].replace('_',' '),'')); return title+' '+str(r['value'])+unit
    return r['case'].replace('_',' ')

def hours(s,origin): return (datetime.fromisoformat(s)-origin).total_seconds()/3600

def views(key, values, root=ROOT, light=False):
    """List of (title, svg) using reports for the selected scenario only."""
    v=values; result=[]
    def add(name,fn):
        try: result.append((name,fn()))
        except (OSError,ValueError,TypeError,KeyError,IndexError,OverflowError): pass
    def read(name): return load(name,root)
    def bar(t,s,items,u=''): return bars(t,s,items,u,light)
    if key=='catalog':
        from .catalog_summary import summarize_catalog
        def catalog_card():
            info=summarize_catalog(root,v.get('search',''))
            body=''
            for i,(name,value) in enumerate([('MATCHING OBJECTS',info['matches']),('MATCHING RECORDS',info['matching_records']),('ALL LOCAL OBJECTS',info['objects'])]):
                x=24+i*225;body+=f'<rect x="{x}" y="83" width="211" height="84" rx="9" fill="#514A88" opacity=".55"/>'+text(x+12,107,name,11)+text(x+12,147,value,28,'#F5F3FF')
            if not info['matches']:
                body+=text(24,213,'No matching satellite found in local catalog.',18,'#F5F3FF')+text(24,242,'Import an elements file or use Online Data Center when allowed.',13)+text(24,270,'Search is local; it does not request the network.',13)
            else:
                body+=text(24,205,'Matched record formats: '+', '.join(f'{k}: {n}' for k,n in sorted(info['formats'].items())),14)+text(24,233,'Latest element status: '+', '.join(f'{k}: {n}' for k,n in sorted(info['ages'].items())),14)+text(24,270,'Open Records for individual elements and epochs.',13)
            body+=text(24,344,'Counts describe the local cache only. Not a complete satellite catalog.',12)
            return frame('Local catalog search','Query: '+(info['query'][:60] or '(all objects)'),body,light)
        add('Search summary',catalog_card)
    elif key=='emergency':
        from .map_charts import map_svg
        def context():
            m=read('emergency_report.json');return m, m['data_kind']+' · geometric research only'
        def overview():
            m,sub=context();body=''
            values=[('WEIGHTED SAMPLED COVERAGE',f"{m['weighted_mean_percent']:.2f}%"),('ALL SAMPLES SIMULTANEOUS',f"{m['all_samples_percent']:.2f}%"),('SATELLITES / GRID CELLS',f"{m['satellite_count']} / {m['sample_count']}"),('ANALYSIS DURATION',f"{hours(m['end_utc'],datetime.fromisoformat(m['start_utc'])):.0f} h")]
            for i,(name,val) in enumerate(values):
                x=24+(i%2)*339;y=76+(i//2)*108
                body+=f'<rect x="{x}" y="{y}" width="325" height="94" rx="10" fill="#514A88" opacity=".55"/>'+text(x+14,y+26,name,11)+text(x+14,y+65,val,29,'#F5F3FF')
            body+=text(24,310,'UTC start: '+m['start_utc'][:19]+'Z',12)+text(24,337,'Sample sites are hypothetical; no communication guarantee.',13)+text(24,360,'Not independently validated.',12)
            return frame('Civil emergency research',sub,body,light)
        def schedule():
            m,sub=context();origin=datetime.fromisoformat(m['start_utc']);duration=hours(m['end_utc'],origin); names=[r['name'] for r in m['sites']];body=''; x=lambda h: 115+565*h/duration
            for i in range(5):
                h=duration*i/4;body+=f'<path d="M{x(h)} 90 V295" stroke="#514A88"/>'+text(x(h),320,f'{h:.0f} h',11,anchor='middle')
            for i,name in enumerate(names):
                y=100+i*66;body+=text(24,y+22,name,12)+f'<rect x="115" y="{y}" width="565" height="30" rx="5" fill="#514A88"/>'
                for r in read('emergency_windows.csv'):
                    if r['site']!=name: continue
                    a,b=hours(r['start_utc'],origin),hours(r['end_utc'],origin);body+=f'<rect x="{x(a)}" y="{y}" width="{max(0,x(b)-x(a))}" height="30" fill="#62E1D2"/>'+hit((x(a)+x(b))/2,y+15,name+' | '+r['start_utc']+' to '+r['end_utc'])
            body+=text(24,350,'Teal = at least one satellite above mask; grey = geometric gap.',12)
            return frame('Access schedule (UTC)',sub,body,light)
        add('Research overview',overview)
        add('Access schedule',schedule)
        add('Site coverage',lambda:bar('Sample-site coverage',context()[1],[(r['name'],r['coverage_percent']) for r in read('emergency_sites.csv')],'%'))
        add('Longest geometric gap',lambda:bar('Longest gap',context()[1],[(r['name'],num(r['max_gap_s'])/60) for r in read('emergency_sites.csv')],'min'))
        add('Regional coverage map',lambda:map_svg('Sampled regional coverage',context()[1],[],light,read('emergency_region.csv')))
        add('Regional heatmap',lambda:read('emergency_heatmap.svg'))
        def counts():
            m,sub=context();origin=datetime.fromisoformat(m['start_utc']);rows=read('emergency_counts.csv');series=[]
            for site in m['sites']:
                n=site['name'];series.append((n,[(hours(r[k],origin),r['visible_count']) for r in rows if r['site']==n for k in ('start_utc','end_utc')]))
            return xy('Simultaneous visible objects',sub,series,'Hours from start','Count',light)
        add('Visibility counts',counts)
    elif key=='ml':
        base='ml/'+v['mode']+'/'
        dataset=root/'output'/base/'dataset.csv'
        if dataset.exists():
            import hashlib
            try:
                if read(base+'metrics.json').get('dataset_sha256')!=hashlib.sha256(dataset.read_bytes()).hexdigest(): return []
            except (OSError,ValueError,TypeError): return []
        add('Model MAE',lambda:bar('Model comparison','Held-out scenarios · lower is better',[(n.replace('_',' '),m['mae_pp']) for n,m in read(base+'metrics.json')['models'].items()],'pp'))
        add('Model RMSE',lambda:bar('Model RMSE','Held-out scenarios · lower is better',[(n.replace('_',' '),m['rmse_pp']) for n,m in read(base+'metrics.json')['models'].items()],'pp'))
        add('Model R²',lambda:bar('Coefficient of determination','Held-out scenarios · higher is better',[(n.replace('_',' '),m['r2']) for n,m in read(base+'metrics.json')['models'].items()]))
        add('Feature importance',lambda:bar('Random forest features','Model-specific importance · not causality',[(n,100*num(a)) for n,a in sorted(read(base+'metrics.json')['rf_feature_importance'].items(),key=lambda x:-x[1])],'%'))
        add('Predicted vs simulated',lambda:xy('Predicted vs simulated','Random forest · test samples only',[('Random forest',[(r['simulated_coverage_percent'],r['random_forest_prediction_percent']) for r in read(base+'predictions.csv')])],'Simulated coverage (%)','Predicted (%)',light,(0,100,0,100),True,True))
        add('Residuals',lambda:xy('Random forest residuals','Prediction minus simulation · held-out rows',[('Residual',[(r['simulated_coverage_percent'],r['rf_error_pp']) for r in read(base+'predictions.csv')])],'Simulated coverage (%)','Residual (pp)',light,scatter=True))
    elif key=='passes':
        stem=f"batch_{v['count']}_{v['days']}d"; report=stem+'.json'; passes=stem+'_passes.csv'
        def timeline():
            info=read(report); origin=datetime.fromisoformat(info['start_utc']); end=hours(info['end_utc'],origin); ids=list(map(str,info['satellite_ids'])); rows=read(passes); index={s:i for i,s in enumerate(ids)}; body=''; h=230/max(1,len(ids))
            for i in range(5):
                x=100+570*i/4; body+=f'<path d="M{x} 85 V315" stroke="#514A88"/>'+text(x,337,f'{end*i/4:.1f}',11,anchor='middle')
            for s,i in index.items():
                if len(ids)<=20 or i%max(1,len(ids)//10)==0: body+=text(92,85+(i+.7)*h,s,10,anchor='end')
            for r in rows:
                i=index[r['catalog_id']]; a=hours(r['start_utc'],origin); b=hours(r['end_utc'],origin); body+=f'<rect x="{100+570*a/end:.3f}" y="{85+i*h:.3f}" width="{570*(b-a)/end:.3f}" height="{max(.8,h*.75):.2f}" fill="{COLORS[i%len(COLORS)]}"/>'+hit(100+570*(a+b)/(2*end),85+(i+.4)*h,f"{r['catalog_id']} | {r['start_utc']} → {r['end_utc']} UTC")
            body+=text(385,362,'Hours from scenario start (UTC)',12,anchor='middle')
            return frame('Geometric access timeline',f"{info['data_kind']} · {info['pass_count']} passes · {info['coverage_percent']:.2f}% coverage",body,light)
        add('Access timeline',timeline)
        def skyplot():
            rows=read(stem+'_skyplot.csv')
            if not rows: raise ValueError('No passes')
            cx,cy,radius=360,211,126; body=''
            for e in (0,30,60):
                radius2=radius*(90-e)/90
                body+=f'<circle cx="{cx}" cy="{cy}" r="{radius2}" stroke="#514A88" fill="none"/>'+text(cx+radius2+5,cy+4,str(e)+'°',10)
            body+=text(cx,73,'N',12,anchor='middle')+text(cx+radius+18,cy+4,'E',12)+text(cx,cy+radius+18,'S',12,anchor='middle')+text(cx-radius-18,cy+4,'W',12,anchor='end')
            pts=[]
            for row in rows:
                az=math.radians(num(row['azimuth_deg'])); el=num(row['elevation_deg']); r=radius*(90-el)/90; pts.append((cx+r*math.sin(az),cy-r*math.cos(az)))
            body+=f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x,y in pts)}" stroke="#62E1D2" stroke-width="2.5" fill="none"/>'
            for (x,y),c in [(pts[0],'#A99AFF'),(pts[-1],'#FFC28C')]: body+=f'<circle cx="{x}" cy="{y}" r="4" fill="{c}"/>'
            return frame('Example pass skyplot','First pass of first visible satellite · ID '+rows[0]['catalog_id']+' · geometric elevation',body,light)
        add('Example skyplot',skyplot)
        add('Benchmark runs',lambda:bar('Execution time','Saved batch report',[(f'Run {i+1}',x) for i,x in enumerate(read(report)['seconds'])],'s'))
        add('Peak elevation',lambda:xy('Peak elevation by pass','Each point is a computed pass',[('Peak elevation',[(i+1,r['peak_elevation_deg']) for i,r in enumerate(read(passes))])],'Pass index','Elevation (deg)',light,scatter=True))
    elif key=='coverage':
        def heatmap():
            rows=read('coverage_region.csv'); info=read('coverage_report.json'); lats=sorted({num(r['latitude_deg']) for r in rows},reverse=True); lons=sorted({num(r['longitude_deg']) for r in rows}); dx=580/len(lons); dy=224/len(lats); body=''
            for r in rows:
                value=num(r['coverage_percent']); y=90+lats.index(num(r['latitude_deg']))*dy; x=84+lons.index(num(r['longitude_deg']))*dx; f=max(0,min(1,value/100)); a=(50,43,113); b=(98,225,210); color='#'+''.join(f'{round(u+(v-u)*f):02x}' for u,v in zip(a,b)); body+=f'<rect x="{x:.2f}" y="{y:.2f}" width="{dx-2:.2f}" height="{dy-2:.2f}" rx="3" fill="{color}"/>'+text(x+dx/2,y+dy/2+4,f'{value:.1f}%',10,'#17163F' if f>.55 else '#ffffff','middle')
            for j,lat in enumerate(lats): body+=text(76,90+(j+.5)*dy+4,f'{lat:.2f}',10,anchor='end')
            for j,lon in enumerate(lons): body+=text(84+(j+.5)*dx,331,f'{lon:.2f}',10,anchor='middle')
            body+=text(370,352,'Longitude (deg) · latitude at left',11,anchor='middle')+text(24,370,f"Weighted mean {num(info['weighted_mean_percent']):.2f}%  /  all samples simultaneous {num(info['all_samples_percent']):.2f}%",12)
            return frame('Regional coverage heatmap','Sampled cells · violet 0% to aqua 100% · geometry only',body,light)
        from .map_charts import map_svg
        def region_map(relative):
            rows=read('coverage_region.csv')
            if not rows or 'south' not in rows[0]: raise ValueError('Run updated regional analysis first.')
            return map_svg('Geographic coverage','Sampled geometry · see report for epoch and source · not communication availability',[],light,rows,relative)
        add('Geographic coverage',lambda:region_map(False))
        add('Relative regional contrast',lambda:region_map(True))
        add('Regional heatmap',heatmap)
        add('Site coverage',lambda:bar('Site coverage','Sampled geometry · see report for epoch and source',[(r['name'],r['coverage_percent']) for r in read('coverage_sites.csv')],'%'))
        def countline():
            rows=read('coverage_timeline.csv'); origin=datetime.fromisoformat(rows[0]['start_utc']); pts=[(hours(r[t],origin),r['visible_count']) for r in rows for t in ('start_utc','end_utc')]; return xy('Visible satellites','Reference A · exact intervals',[('Visible count',pts)],'Hours from start','Count',light)
        add('Visibility timeline',countline)
    elif key=='orbit':
        from .map_charts import map_svg
        def mapped():
            rows=read('historical_ground_track.csv')
            try: name=read('orbit_summary.json')['name']
            except OSError: name='Historical ISS'
            return map_svg(name+' ground track','WGS84 · approximate geographic background',[(name,[(r['longitude_deg'],r['latitude_deg']) for r in rows])],light)
        add('Ground track',mapped)
        add('Altitude profile',lambda:xy('Satellite altitude','WGS84 height from saved samples',[('Altitude',[(i,r['height_wgs84_km']) for i,r in enumerate(read('historical_ground_track.csv'))])],'Sample index','Height (km)',light))
        add('Speed profile',lambda:xy('GCRS speed','Inertial velocity magnitude',[('Speed',[(i,r['speed_km_s']) for i,r in enumerate(read('orbit_speed.csv'))])],'Sample index','km/s',light))
    elif key=='dynamics':
        def diff(kind,unit):
            rows=read('dynamics_comparison.csv'); origin=datetime.fromisoformat(rows[0]['time_utc']); return xy('Model '+kind.split('_')[0]+' difference','Relative to SGP4 · not truth error',[(n,[(hours(r['time_utc'],origin),r[k+'_'+kind]) for r in rows]) for n,k in [('Two body','two_body'),('J2','j2')]],'Hours from start',unit,light)
        add('Position difference',lambda:diff('position_diff_km','km'))
        add('Velocity difference',lambda:diff('velocity_diff_km_s','km/s'))
        def j2detail():
            rows=read('dynamics_comparison.csv'); origin=datetime.fromisoformat(rows[0]['time_utc']); return xy('J2 position difference','Separate axis · relative to SGP4',[('J2',[(hours(r['time_utc'],origin),r['j2_position_diff_km']) for r in rows])],'Hours from start','km',light)
        add('J2 detail',j2detail)
        def logdiff():
            rows=read('dynamics_comparison.csv'); origin=datetime.fromisoformat(rows[0]['time_utc']); return xy('Position difference (log10)','Positive differences only · zero values omitted',[(name,[(hours(r['time_utc'],origin),math.log10(num(r[k+'_position_diff_km']))) for r in rows if num(r[k+'_position_diff_km'])>0]) for name,k in [('Two body','two_body'),('J2','j2')]],'Hours from start','log10(km)',light)
        add('Log position difference',logdiff)
        from .map_charts import map_svg
        add('Model ground tracks',lambda:map_svg('Model ground tracks','WGS84 · historical models',[(name,[(r['longitude_deg'],r['latitude_deg']) for r in read(file+'_track.csv')]) for name,file in [('Two body','two_body'),('J2','j2'),('SGP4','sgp4')]],light))
    elif key=='sensitivity':
        stem=f"sensitivity_{v['factor']}_{v['hours']}h.csv"
        add('Coverage by case',lambda:bar('Sensitivity experiment','One factor at a time',[(case_label(r),r['coverage_percent']) for r in read(stem)],'%'))
        add('Coverage change',lambda:bar('Change from baseline','Signed difference in coverage',[(case_label(r),r['delta_coverage_pp']) for r in read(stem)],'pp'))
        def tornado():
            groups={}
            for row in read(stem):
                if row.get('factor') and row.get('value') not in ('',None): groups.setdefault(row['factor'],[]).append((case_label(row),num(row['delta_coverage_pp'])))
            pairs=sorted((v for v in groups.values() if len(v)==2),key=lambda a:abs(a[0][1]-a[1][1]),reverse=True)
            if not pairs: raise ValueError('No paired factors')
            span=max(abs(v) for pair in pairs for _,v in pair) or 1; center=435; body=f'<path d="M{center} 78 V340" stroke="#D8D0FF" stroke-dasharray="3 3"/>'
            for i,pair in enumerate(pairs):
                for j,(name,v) in enumerate(pair):
                    y=83+i*48+j*20;x=center+v*210/span; c=COLORS[j];body+=text(24,y+12,name,11)+f'<rect x="{min(x,center)}" y="{y}" width="{abs(x-center)}" height="12" rx="3" fill="{c}"/>'+text(696,y+12,f'{v:+.2f} pp',10,anchor='end')+hit((x+center)/2,y+6,f'{name}: {v:+.3f} pp')
            body+=text(center,364,'0 pp · baseline',11,anchor='middle');return frame('Sensitivity tornado','Paired low/high deviations · sorted by range',body,light)
        add('Tornado summary',tornado)
    elif key=='tests':
        from .overview_identity import recorded_tests
        def test_card():
            value,detail=recorded_tests(root)
            return frame('Software regression','Last completed local unittest transcript',text(24,125,'PASSED / TOTAL',14)+text(24,200,value,62,'#F5F3FF')+text(24,250,detail,13)+text(24,332,'Software tests do not establish scientific or operational acceptance.',12),light)
        add('Regression summary',test_card)
    elif key=='validation':
        from .phase15_display import phase15_state, PASS, TIMING, READY
        def phase15_card():
            r,detail=phase15_state(root)
            if r is None:
                return frame('Phase 15 evidence unavailable','No numerical pass inferred from missing or stale local files',text(24,112,'Run the Phase 15 audit and refresh.',20,'#FFC28C')+text(24,150,'See Data & details for the specific reason.',13),light)
            body=''
            for i,(name,ref) in enumerate(r['references'].items()):
                y=75+i*83
                body+=f'<rect x="24" y="{y}" width="672" height="74" rx="8" fill="#514A88" opacity=".55"/>'+text(38,y+22,name+' · '+str(ref.get('reference_provenance',{}).get('version','')),15,'#F5F3FF')
                if ref['status']==PASS:
                    body+=text(678,y+22,'NUMERICAL PASS',13,'#62E1D2','end')+text(38,y+44,f"Max AOS: {ref['aos']['max_abs_s']:.6f} s   |   Max LOS: {ref['los']['max_abs_s']:.6f} s",14)+text(38,y+63,f"{ref['matched']} matched · {ref['missed']} missed · {ref['extra']} extra · {ref['ambiguous_rows']} ambiguous",12)
                else: body+=text(38,y+47,ref['status'],14,'#FFC28C')
            b=r['benchmark']; body+=text(24,267,'RFP: timing difference ≤ 30 s  |  computation ≤ 10 s',15,'#F5F3FF')
            body+=text(24,294,f"50 real objects / 24 h · max {b['max_seconds']:.6f} s / 5 runs" if b['status']==TIMING else 'Benchmark: '+b['status'],14)
            body+=text(24,326,'Submitted evidence ready for review' if r['status']==READY else r['status'],15,'#FFC28C')+text(24,350,'Geometric agreement only · no formal acceptance or observed orbit truth.',12)
            return frame('Dual-reference scientific comparison','Phase 15 · frozen public GP dataset · 100 cases',body,light)
        add('Phase 15 · scientific dashboard',phase15_card)
        def phase15_errors():
            r,detail=phase15_state(root)
            if r is None: raise ValueError(detail)
            pairs=[(name+' '+metric.upper(),ref[metric]['max_abs_s']) for name,ref in r['references'].items() if ref['status']==PASS for metric in ('aos','los')]
            return bar('Maximum timing discrepancies','Phase 15 · submitted references · RFP ≤ 30 s',pairs,'s')
        add('Phase 15 · timing discrepancies',phase15_errors)
        def phase15_timing():
            r,detail=phase15_state(root)
            if r is None or r['benchmark']['status']!=TIMING: raise ValueError(detail or 'Benchmark not ready')
            return bar('Real-data batch performance','50 objects / 24 h · 5 local runs · target ≤ 10 s',[(f'Run {i+1}',v) for i,v in enumerate(r['benchmark']['seconds'])],'s')
        add('Phase 15 · five benchmark runs',phase15_timing)
        def acceptance_card():
            from scientific_acceptance import audit
            r=audit(root/'output/validation'); body=''
            for i,(name,status) in enumerate([(n,v['status']) for n,v in r['references'].items()]+[('Benchmark',r['benchmark']['status'])]):
                y=81+i*66; body+=f'<rect x="24" y="{y}" width="672" height="55" rx="8" fill="#514A88" opacity=".55"/>'+text(38,y+20,name,12)+text(38,y+42,status,16,'#F5F3FF')
            body+=text(24,311,r['status'],15,'#FFC28C')+text(24,338,'Formal acceptance: not certified · submitted evidence only',12)
            return frame('Legacy scientific acceptance','Earlier output/validation · not Phase 15',body,light)
        add('Acceptance dashboard',acceptance_card)
        add('Self-check errors',lambda:bar('Internal self-check','Artificial windows · NOT external validation',[(k.upper(),read('validation/self_check_report.json')[k]['max_abs_s']) for k in ('aos','los')],'s'))
        from validation import digest
        def external(p):
            info=read('validation/'+p+'_report.json')
            if info.get('reference_provenance',{}).get('manifest_sha256')!=digest(root/'output/validation/manifest.json') or info.get('astravis_csv_sha256')!=digest(root/'output/validation/astravis.csv'): raise ValueError('Stale reference report')
            return info
        def external_errors(p):
            info=external(p); return bar(p.upper()+' reference errors','External comparison · '+str(info.get('status')),[(k.upper(),info[k]['max_abs_s']) for k in ('aos','los')],'s')
        def distribution(p):
            external(p); rows=read('validation/'+p+'_details.csv'); return xy(p.upper()+' signed timing errors','Matched windows · full and clipped cases shown as available',[(k.upper(),[(i+1,r[k+'_error_s']) for i,r in enumerate(rows) if r.get(k+'_error_s') not in ('',None)]) for k in ('aos','los')],'Row index','Signed error (s)',light,scatter=True)
        for provider in ('stk','orekit'):
            add(provider.upper()+' external errors',lambda p=provider:external_errors(p))
            add(provider.upper()+' error distribution',lambda p=provider:distribution(p))
    return result
