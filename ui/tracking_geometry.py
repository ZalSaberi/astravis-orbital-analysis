"""Inverse orthographic globe renderer. Lighting is illustrative, not solar geometry."""
import numpy as np
from math import radians,sin,cos

def globe_pixels(texture,size,lon,lat):
    yy,xx=np.mgrid[:size,:size].astype(np.float32); x=(xx+.5-size/2)/(size/2); y=-(yy+.5-size/2)/(size/2)
    rr=x*x+y*y; z=np.sqrt(np.maximum(0,1-rr)); a,b=radians(lon),radians(lat)
    X=-sin(a)*x-sin(b)*cos(a)*y+cos(b)*cos(a)*z
    Y=cos(a)*x-sin(b)*sin(a)*y+cos(b)*sin(a)*z
    Z=cos(b)*y+sin(b)*z
    lng=np.arctan2(Y,X); phi=np.arcsin(np.clip(Z,-1,1)); h,w=texture.shape[:2]
    # Bilinear sampling with wrap at antimeridian and clamped poles.
    u=(lng/(2*np.pi)+.5)*w-.5; v=np.clip((.5-phi/np.pi)*h-.5,0,h-1)
    uf=np.floor(u); vf=np.floor(v); u0=uf.astype(np.int32)%w; u1=(u0+1)%w; v0=vf.astype(np.int32); v1=np.minimum(v0+1,h-1)
    du=(u-uf)[...,None]; dv=(v-vf)[...,None]
    pix=(texture[v0,u0,:3]*(1-du)+texture[v0,u1,:3]*du)*(1-dv)+(texture[v1,u0,:3]*(1-du)+texture[v1,u1,:3]*du)*dv
    shade=np.clip(.48+.50*(-.38*x+.32*y+.86*z),.32,1.)
    out=np.zeros((size,size,4),dtype=np.uint8);out[:,:,:3]=np.clip(pix*shade[...,None],0,255).astype(np.uint8)
    # Subpixel antialias at silhouette; fully transparent outside.
    out[:,:,3]=(np.clip((1-np.sqrt(rr))*size/2+.5,0,1)*255).astype(np.uint8)
    return out
