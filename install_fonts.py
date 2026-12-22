"""Install app-local open fonts from their official Google Fonts repository. No OS install."""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import os
ROOT=Path(__file__).resolve().parent/'assets'/'fonts'
BASE='https://raw.githubusercontent.com/google/fonts/main/ofl/'
FILES={'inter':('Inter[opsz,wght].ttf','Inter.ttf'), 'spacegrotesk':('SpaceGrotesk[wght].ttf','SpaceGrotesk.ttf'), 'jetbrainsmono':('JetBrainsMono[wght].ttf','JetBrainsMono.ttf')}
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    for folder,(remote,local) in FILES.items():
        for name,dest in [(remote,local),('OFL.txt',folder+'-OFL.txt')]:
            with urlopen(BASE+folder+'/'+quote(name),timeout=30) as resp: data=resp.read(8_000_001)
            if not data or len(data)>8_000_000 or (dest.endswith('.ttf') and data[:4] not in (b'\x00\x01\x00\x00',b'OTTO',b'ttcf')): raise ValueError('Invalid download: '+name)
            if dest.endswith('.txt') and b'SIL OPEN FONT LICENSE' not in data: raise ValueError('Missing OFL license')
            target=ROOT/dest; tmp=target.with_suffix('.tmp'); tmp.write_bytes(data); os.replace(tmp,target)
            print('Installed:',target.name)
if __name__=='__main__': main()
