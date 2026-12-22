from pathlib import Path
PALETTES = {
    'dark': dict(BG='#17163f',SIDE='#1C1B5A',CARD='#252266',FIELD='#201e50',BORDER='#514a88',TEXT='#F5F3FF',MUTED='#C0B9E6',ACCENT='#B8A7FF',HOVER='#322B71'),
    'light': dict(BG='#F3F1FC',SIDE='#FFFFFF',CARD='#FFFFFF',FIELD='#F9F8FF',BORDER='#DAD4EF',TEXT='#252266',MUTED='#625A87',ACCENT='#55439E',HOVER='#EAE5FA'),
}
def stylesheet(mode='dark'):
    text=Path(__file__).with_name('pleiades.qss').read_text(encoding='utf-8')
    for key,value in PALETTES[mode].items(): text=text.replace('@'+key+'@',value)
    from .fonts import active
    for k,v in active.items(): text=text.replace("$"+k+"$",v)
    return text
