"""Offline low-resolution geographic basemap and sampled coverage overlays."""
from pathlib import Path
import json, math
from functools import lru_cache
@lru_cache(maxsize=1)
def land():
    return json.loads((Path(__file__).resolve().parents[1]/'assets/maps/land.json').read_text(encoding='utf8'))

def map_svg(title,subtitle,series,light=False,cells=None,relative=False):
    from .charts import frame,text,COLORS,num,hit
    if cells and all(k in cells[0] for k in ('south','west','north','east')):
        xmin=min(num(r['west']) for r in cells); xmax=max(num(r['east']) for r in cells); ymin=min(num(r['south']) for r in cells); ymax=max(num(r['north']) for r in cells)
        dx=max(.05,(xmax-xmin)*.12); dy=max(.05,(ymax-ymin)*.12); xmin-=dx;xmax+=dx;ymin-=dy;ymax+=dy
    else: xmin,xmax,ymin,ymax=-180,180,-90,90
    X=lambda x: 45+630*(x-xmin)/(xmax-xmin); Y=lambda y: 310-236*(y-ymin)/(ymax-ymin)
    body='<defs><clipPath id="mapclip"><rect x="45" y="74" width="630" height="236"/></clipPath></defs><rect x="45" y="74" width="630" height="236" rx="4" fill="#16183D"/><g clip-path="url(#mapclip)">'
    for ring in land():
        if max(p[0] for p in ring)<xmin or min(p[0] for p in ring)>xmax or max(p[1] for p in ring)<ymin or min(p[1] for p in ring)>ymax: continue
        d=' '.join(('M' if i==0 else 'L')+f'{X(x):.1f} {Y(y):.1f}' for i,(x,y) in enumerate(ring)); body+=f'<path d="{d} Z" fill="#3C4265" stroke="#787DA1" stroke-width="0.45"/>'
    for n in range(1,5):
        x=45+630*n/5;y=74+236*n/5;body+=f'<path d="M{x} 74 V310 M45 {y} H675" stroke="#8584ad" opacity=".28"/>'
    if cells:
        values=[num(r['coverage_percent']) for r in cells]; low,high=(min(values),max(values)) if relative else (0,100)
        for r,v in zip(cells,values):
            if not all(k in r for k in ('south','west','north','east')): continue
            f=(v-low)/(high-low) if high>low else .5; c='#'+''.join(f'{round(a+(b-a)*f):02x}' for a,b in zip((86,64,158),(73,222,198)))
            x,y=X(num(r['west'])),Y(num(r['north'])); w,h=X(num(r['east']))-x,Y(num(r['south']))-y
            body+=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" fill-opacity=".75" stroke="#E3DEFF" stroke-width=".6"/>'
            if w>40 and h>17: body+=text(x+w/2,y+h/2+4,f'{v:.1f}%',10,'#FFFFFF','middle')
            body+=hit(x+w/2,y+h/2,f"Sample latitude {r.get('latitude_deg','—')}°, longitude {r.get('longitude_deg','—')}° · {v:.3f}% coverage")
    for i,(name,points) in enumerate(series):
        parts=[]; prev=None
        for x,y in points:
            x,y=num(x),num(y); parts.append(('M' if prev is None or abs(x-prev)>180 else 'L')+f'{X(x):.2f} {Y(y):.2f}');prev=x
        body+=f'<path d="{" ".join(parts)}" stroke="{COLORS[i%len(COLORS)]}" stroke-width="2" fill="none"/>'
    body+='</g>'
    for i in range(5):
        x=xmin+(xmax-xmin)*i/4; y=ymin+(ymax-ymin)*i/4;body+=text(X(x),328,f'{x:.1f}°',10,anchor='middle')+text(39,Y(y)+3,f'{y:.1f}°',10,anchor='end')
    if cells:
        for i in range(60):
            f=i/59;c='#'+''.join(f'{round(a+(b-a)*f):02x}' for a,b in zip((86,64,158),(73,222,198)));body+=f'<rect x="{250+i*4}" y="343" width="4" height="8" fill="{c}"/>'
        body+=text(244,351,f'{low:.1f}%',10,anchor='end')+text(496,351,f'{high:.1f}%',10)+text(24,369,'Sampled cells · '+('relative scale' if relative else 'absolute 0–100%'),11)
    else:
        for i,(n,_) in enumerate(series): body+=text(50+i*195,351,n,11,COLORS[i%len(COLORS)])
    body+=text(696,369,'Natural Earth 1:110m',9,anchor='end')
    return frame(title,subtitle,body,light)
