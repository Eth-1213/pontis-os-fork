#!/usr/bin/env python3
"""Écran de chargement : les grains sortent du P puis tournent autour.
Écrit les images du thème Plymouth : c0 à c71 (apparition), c72 à c143 (boucle). GPL-3.0."""
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

RACINE = Path(__file__).resolve().parents[2]
THEME = RACINE / "config/includes.chroot/usr/share/plymouth/themes/pontis"
W,H=1280,800
R=np.random.default_rng(5)
logo=Image.open(THEME / "logo.png").convert("RGBA")
logo=logo.resize((480,480),Image.LANCZOS)
M=np.zeros((H,W),np.float32); a=np.array(logo.split()[3],np.float32)/255
M[H//2-240:H//2+240, W//2-240:W//2+240]=a
ys,xs=np.nonzero(M>.8); cy=(ys.min()+ys.max())/2; cx=(xs.min()+xs.max())/2
N=8000
k=R.integers(0,len(xs),N); src=np.stack([xs[k],ys[k]],1)+R.random((N,2))
tail=R.random(N)**1.7                       # 0 = tête de la comète
off=tail*4.6
n1,n2=R.normal(size=N),R.normal(size=N)
spread=8+18*tail
size=R.random(N)
retard=R.random(N)*.75+tail*.35
dust=R.random(N)<.05
col=np.array([46,196,182],np.float32)/255; hot=np.array([215,255,250],np.float32)/255
def smooth(x): x=np.clip(x,0,1); return x*x*x*(x*(6*x-15)+10)
def angle(t):                                # vitesse qui monte doucement puis reste régulière
    u=np.maximum(0,t-1.1); ramp=2.0
    s=np.where(u<ramp,u*u/(2*ramp),u-ramp/2)
    return 2*np.pi/2.4*s          # un tour en 2,4 s : la boucle est sans raccord
def orbit(t, gonflement=0.0):
    th=angle(t)-off+np.pi*.5
    rx=232+n1*spread*np.where(dust,2.6,1); x=np.cos(th)*rx; y=np.sin(th)*rx*(.30+.16*gonflement)+n2*spread*.75*np.where(dust,2.6,1)
    c,s=np.cos(-.24),np.sin(-.24)
    return cx+x*c-y*s, cy+x*s+y*c+8, np.sin(th)
def splat(buf,x,y,rgb):
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=x-x0; fy=y-y0
    ok=(x0>=0)&(x0<W-1)&(y0>=0)&(y0<H-1)
    for dx,dy,w in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
        i=(y0[ok]+dy)*W+x0[ok]+dx
        for c in range(3): buf[c]+=np.bincount(i,weights=(rgb[:,c]*w)[ok],minlength=W*H)
def glow(layer):
    im=Image.fromarray((np.clip(layer,0,1)*255).astype(np.uint8))
    a=np.array(im.filter(ImageFilter.GaussianBlur(3)),np.float32)/255
    b=np.array(im.resize((W//4,H//4),Image.BOX).filter(ImageFilter.GaussianBlur(5)).resize((W,H),Image.BILINEAR),np.float32)/255
    return layer+a*.9+b*1.3
def frame(t, gonflement=0.0, voile=1.0, p=1.0):
    # voile : lumière restante de la traînée ; p : présence du P (utilisés par ouverture.py)
    back=np.zeros((3,W*H)); front=np.zeros((3,W*H))
    for sub,poids in ((0,.45),(.006,.33),(.012,.22)):          # flou de mouvement
        ti=t-sub
        ox,oy,z=orbit(ti, gonflement)
        f=smooth((ti-1.1-retard)/1.25)
        # sortie du P en tourbillon
        swirl=np.sin(np.pi*f)*70
        dx,dy=src[:,0]-cx,src[:,1]-cy; d=np.hypot(dx,dy)+1e-3
        x=src[:,0]*(1-f)+ox*f + (-dy/d+dx/d*.45)*swirl
        y=src[:,1]*(1-f)+oy*f + ( dx/d+dy/d*.45)*swirl*.6
        born=smooth((ti-1.1-retard)/.3)
        head=np.exp(-off*2.2)
        lum=(.10+.7*(1-tail)**2+.55*head)*(.45+.75*size)*born*poids
        lum*=1-.45*f*np.clip(-z,0,1)                             # derrière : plus sombre
        lum*=(1+.5*(1-f))*voile
        rgb=(col+(hot-col)*np.clip(head*1.2,0,1)[:,None])*lum[:,None]*1.15
        behind=(z<0)&(f>.5)
        splat(back,x[behind],y[behind],rgb[behind]); splat(front,x[~behind],y[~behind],rgb[~behind])
    back=glow(np.moveaxis(back.reshape(3,H,W),0,2).astype(np.float32))
    front=glow(np.moveaxis(front.reshape(3,H,W),0,2).astype(np.float32))
    out=back*(1-M[...,None]*p)+M[...,None]*p
    out=out+front*(1-np.clip(out,0,1)*.15)
    out=1-np.exp(-np.clip(out,0,None)*1.9)
    out=out/(1-np.exp(-1.9))
    return (np.clip(out,0,1)*255).astype(np.uint8)


def image(i):
    t = 1.1 + i/30 if i < 72 else 3.5 + (i-72)/30
    im = Image.fromarray(frame(t)).crop((W//2-360, H//2-200, W//2+360, H//2+200))
    im.quantize(256, dither=Image.Dither.NONE).save(THEME / f"c{i}.png", optimize=True)


if __name__ == "__main__":
    with Pool() as p:
        p.map(image, range(144))
