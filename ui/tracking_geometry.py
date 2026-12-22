"""NumPy-only inverse orthographic projection and shaded Earth texture."""
import numpy as np
from math import radians,sin,cos

def globe_pixels(texture,size,lon,lat):
    yy,xx=np.mgrid[:size,:size]; x=(xx+.5-size/2)/(size/2); y=-(yy+.5-size/2)/(size/2)
    rr=x*x+y*y; valid=rr<=1; z=np.sqrt(np.maximum(0,1-rr)); a,b=radians(lon),radians(lat)
    X=-sin(a)*x-sin(b)*cos(a)*y+cos(b)*cos(a)*z
    Y=cos(a)*x-sin(b)*sin(a)*y+cos(b)*sin(a)*z
    Z=cos(b)*y+sin(b)*z
    lng=np.arctan2(Y,X); phi=np.arcsin(np.clip(Z,-1,1)); h,w=texture.shape[:2]
    u=((lng/(2*np.pi)+.5)*w).astype(int)%w; v=np.clip(((.5-phi/np.pi)*h).astype(int),0,h-1)
    # Decorative fixed camera-space lighting, not a physical day/night terminator.
    shade=np.clip(.55+.42*(-.45*x+.35*y+.82*z),.32,1.)
    out=np.zeros((size,size,4),dtype=np.uint8);out[:,:,:3]=np.clip(texture[v,u,:3]*shade[:,:,None],0,255).astype(np.uint8);out[:,:,3]=valid*255
    return out
