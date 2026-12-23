"""Explicit, date-labelled NASA GIBS imagery download. No automatic polling."""
from datetime import date,datetime,timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import argparse,os,tempfile

BASE='https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi'
LAYER='VIIRS_NOAA20_CorrectedReflectance_TrueColor'
WIDTH,HEIGHT=2048,1024
MAX_BYTES=16*1024*1024

def imagery_url(day):
    d=date.fromisoformat(day)
    if d.isoformat()!=day or d>datetime.now(timezone.utc).date():raise ValueError('Choose a valid UTC date, not in the future.')
    return BASE+'?'+urlencode(dict(SERVICE='WMS',VERSION='1.3.0',REQUEST='GetMap',LAYERS=LAYER,STYLES='',CRS='EPSG:4326',BBOX='-90,-180,90,180',WIDTH=WIDTH,HEIGHT=HEIGHT,FORMAT='image/png',TRANSPARENT='TRUE',TIME=day))

def download(url):
    with urlopen(Request(url,headers={'User-Agent':'ASTRAVIS/0.11.1'}),timeout=35) as res:
        if res.status!=200:raise OSError(f'HTTP {res.status}')
        data=res.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError('Imagery response too large.')
    return data

def validate_png(data):
    # Cheap preflight before Qt decodes; reject XML error messages and unexpected sizes.
    if len(data)<33 or len(data)>MAX_BYTES or data[:8]!=b'\x89PNG\r\n\x1a\n' or data[12:16]!=b'IHDR':raise ValueError('Expected a NASA PNG image, not an error response.')
    if (int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big'))!=(WIDTH,HEIGHT):raise ValueError('Unexpected image dimensions.')

def fetch_imagery(day,folder,fetch=download):
    url=imagery_url(day);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);target=folder/f'viirs-{day}.png'
    data=target.read_bytes() if target.exists() else fetch(url);validate_png(data)
    from PyQt6.QtGui import QImage
    im=QImage.fromData(data,'PNG')
    if im.isNull() or (im.width(),im.height())!=(WIDTH,HEIGHT):raise ValueError('NASA image could not be decoded.')
    # Reject completely transparent or uniform missing-data images.
    pixels=[im.pixelColor(x,y) for y in range(32,HEIGHT,64) for x in range(32,WIDTH,64)]
    colors={(p.red(),p.green(),p.blue()) for p in pixels if p.alpha()>0}
    if len(colors)<8:raise ValueError('No usable imagery for this date.')
    if not target.exists():
        fd,tmp=tempfile.mkstemp(dir=folder,suffix='.tmp')
        try:
            with os.fdopen(fd,'wb') as f:f.write(data)
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    return target

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('date');p.add_argument('--cache',default='data/earth_imagery');a=p.parse_args();print('IMAGERY_OK',fetch_imagery(a.date,a.cache),flush=True)
if __name__=='__main__':main()
