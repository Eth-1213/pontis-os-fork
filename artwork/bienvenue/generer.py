#!/usr/bin/env python3
"""Génère les animations fixes de pontis-bienvenue (bulles, loupe, ordinateur, logo) en planches PNG transparentes.

    python3 artwork/bienvenue/generer.py          # nécessite Pillow, numpy, et les polices Inter et WenQuanYi Zen Hei

Les objets qui changent à l'usage (globe, symbole Wi-Fi, jeton du profil) sont dessinés en cairo par
config/includes.chroot/usr/local/lib/pontis/dessins_bienvenue.py.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "config/includes.chroot/usr/local/share/pontis/bienvenue"
INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
TEAL, NAVY = (46, 196, 182), (14, 18, 48)
N = 520; CX = CY = N / 2; FOC_PLAN = 900
S = 3; BIG = N * S; FOC = 1100

def coeffs(dst,w,h):
    src=[(0,0),(w,0),(w,h),(0,h)]
    A=[];B=[]
    for (x,y),(u,v) in zip(dst,src):
        A.append([x,y,1,0,0,0,-u*x,-u*y]); B.append(u)
        A.append([0,0,0,x,y,1,-v*x,-v*y]); B.append(v)
    return np.linalg.solve(np.array(A,float),np.array(B,float)).tolist()
def proj(p):
    x, y, z = p; k = FOC_PLAN / (FOC_PLAN + z); return (CX + x * k, CY - y * k)
def rotY(p,a):
    x,y,z=p; c,s=math.cos(a),math.sin(a); return (x*c+z*s,y,-x*s+z*c)
def rotX(p,a):
    x,y,z=p; c,s=math.cos(a),math.sin(a); return (x,y*c-z*s,y*s+z*c)
def plaquer(canvas,img,coins3d,ombre=1.0):
    """colle img sur le quadrilatère 3D (coins: HG,HD,BD,BG)."""
    dst=[proj(c) for c in coins3d]
    w,h=img.size
    out=img.transform((N,N),Image.PERSPECTIVE,coeffs(dst,w,h),Image.BICUBIC)
    if ombre<1:
        r,g,b,a=out.split(); 
        out=Image.merge("RGBA",(r.point(lambda v:int(v*ombre)),g.point(lambda v:int(v*ombre)),b.point(lambda v:int(v*ombre)),a))
    canvas.alpha_composite(out)
def cl(x): return max(0.0,min(1.0,x))
def so(x): x=cl(x); return 1-(1-x)**3
def back(x,c1=1.7):
    x=cl(x); return 1+(c1+1)*(x-1)**3+c1*(x-1)**2


def vide():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def recadrer(im, taille):
    """Même cadrage que les maquettes : zone 420×420 d'une toile 520×520."""
    return im.crop((50, 60, 470, 480)).resize((taille, taille), Image.LANCZOS)


def reduire(calque, taille):
    return calque.resize((1040, 1040), Image.LANCZOS).crop((100, 120, 940, 960)).resize((taille, taille), Image.LANCZOS)


def calque():
    im = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


# ---------- Langue : trois bulles qui glissent depuis les côtés ----------
def _bulles():
    ims = []
    for mot, police, coul in (("Hello", INTER, TEAL), ("こんにちは", CJK, NAVY), ("Hola", INTER, (236, 112, 90))):
        im = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 299, 160), 44, fill=coul + (255,)); d.polygon([(70, 150), (60, 199), (120, 152)], fill=coul + (255,))
        f = ImageFont.truetype(police, 70)
        while d.textlength(mot, font=f) > 250:
            f = ImageFont.truetype(police, f.size - 4)
        d.text((150, 80), mot, font=f, fill=(255, 255, 255), anchor="mm"); ims.append(im)
    return ims


def langue(p, taille, ims=None):
    ims = ims or _bulles()
    c = vide(); elements = []
    for k, pos in enumerate(((55, 112, 0), (-50, 4, -40), (40, -104, -80))):
        q = cl((p - k * 0.12) / 0.7); e = so(q); alpha = cl(q * 4)
        if alpha <= 0.01:
            continue
        sens = 1 if k % 2 == 0 else -1
        x = pos[0] - (1 - e) * 380 * sens
        coins = [rotY(v, (1 - e) * 0.9 * sens) for v in ((-128, 74, 0), (128, 74, 0), (128, -74, 0), (-128, -74, 0))]
        coins = [(v[0] + x, v[1] + pos[1], v[2] + pos[2]) for v in coins]
        im = ims[k].copy()
        if alpha < 1:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        elements.append((pos[2], im, coins))
    for _, im, coins in sorted(elements, key=lambda t: -t[0]):
        plaquer(c, im, coins, 1)
    return c.resize((taille, taille), Image.LANCZOS)


# ---------- Conditions : la loupe sur la feuille ----------
def feuille_tex(w=300,h=280):
    im=Image.new("RGBA",(w,h),(255,255,255,255)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,w-1,h-1),outline=(214,218,230,255),width=2)
    d.rounded_rectangle((24,24,130,40),6,fill=TEAL+(255,))
    y=62
    for k in range(3):
        d.rounded_rectangle((24,y,40,y+14),4,fill=(46,196,182,200))
        for j in range(2):
            d.rounded_rectangle((50,y+j*18-(0 if j==0 else -1),w-26-(50 if j else 0),y+9+j*18),4,fill=(205,211,228,255))
        y+=52
    return im


def conditions(p, taille):
    TEX = feuille_tex()
    c = vide(); ImageDraw.Draw(c).ellipse((130, 425, 390, 452), fill=(30, 40, 90, 24))
    P=[rotX(rotY(q,0.22),-0.5) for q in [(-135,0,-118),(135,0,-118),(135,0,118),(-135,0,118)]]
    P=[(x,y-45,z) for x,y,z in P]
    plaquer(c,TEX,P)
    q=[proj(x) for x in P]
    def bil(u,v):
        top=(q[0][0]+(q[1][0]-q[0][0])*u,q[0][1]+(q[1][1]-q[0][1])*u); bot=(q[3][0]+(q[2][0]-q[3][0])*u,q[3][1]+(q[2][1]-q[3][1])*u)
        return (top[0]+(bot[0]-top[0])*v,top[1]+(bot[1]-top[1])*v)
    e=so(p/0.8)
    e=max(0.0,e)
    u=0.68-0.20*e; v=0.62-0.22*e
    x,y=bil(u,v); S=3; r=72; cx,cy=x-20,y-15
    # ombre portée sur la feuille
    sh=Image.new("RGBA",c.size,(0,0,0,0)); sd=ImageDraw.Draw(sh)
    sd.ellipse((cx-r+14,cy-r+22,cx+r+14,cy+r+22),fill=(30,40,90,55)); c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    L=Image.new("RGBA",(c.size[0]*S,c.size[1]*S),(0,0,0,0)); d=ImageDraw.Draw(L)
    X,Y,R=int(cx*S),int(cy*S),int(r*S)
    # manche
    ux,uy=0.70,0.72; a0=R+6*S; a1=R+118*S; w=17*S
    px,py=-uy,ux
    def pt(a,b): return (X+ux*a+px*b,Y+uy*a+py*b)
    d.polygon([pt(a0-4*S,-w*.6),pt(a1,-w*.5),pt(a1,w*.5),pt(a0-4*S,w*.6)],fill=NAVY)
    d.polygon([pt(a0+30*S,-w*.5),pt(a1-6*S,-w*.45),pt(a1-6*S,-w*.12),pt(a0+30*S,-w*.15)],fill=(46,56,120))
    d.polygon([pt(a0-6*S,-w*.85),pt(a0+34*S,-w*.7),pt(a0+34*S,w*.7),pt(a0-6*S,w*.85)],fill=(150,158,180))
    d.polygon([pt(a0-6*S,-w*.85),pt(a0+34*S,-w*.7),pt(a0+34*S,-w*.25),pt(a0-6*S,-w*.35)],fill=(205,211,228))
    # verre : contenu agrandi de la feuille
    tu=(cx-q[0][0])/(q[1][0]-q[0][0]); 
    u_t=max(0,min(1,u+ (-20)/(q[1][0]-q[0][0]) )); v_t=v+(-15)/(q[3][1]-q[0][1])
    ctx,cty=u_t*TEX.size[0],v_t*TEX.size[1]; half=r*0.5
    crop=TEX.crop((int(ctx-half),int(cty-half),int(ctx+half),int(cty+half)))
    crop=Image.alpha_composite(Image.new("RGBA",crop.size,(255,255,255,255)),crop).resize((2*R,2*R),Image.LANCZOS)
    glass=Image.new("RGBA",(2*R,2*R),(0,0,0,0)); glass.paste(crop,(0,0))
    ov=Image.new("RGBA",(2*R,2*R),(46,196,182,34)); glass=Image.alpha_composite(glass,ov)
    m=Image.new("L",(2*R,2*R),0); ImageDraw.Draw(m).ellipse((0,0,2*R-1,2*R-1),fill=255)
    L.paste(glass,(X-R,Y-R),m)
    # reflets
    d.arc((X-R*.78,Y-R*.78,X+R*.78,Y+R*.78),205,262,fill=(255,255,255,230),width=int(R*.09))
    d.arc((X-R*.78,Y-R*.78,X+R*.78,Y+R*.78),275,292,fill=(255,255,255,200),width=int(R*.09))
    # monture
    for k,(cc,wd) in enumerate(((  (28,150,142),R*.26),((46,196,182),R*.19),((120,230,220),R*.05))):
        off=(0,0,-R*.06)[k]
        d.ellipse((X-R-wd/2+(0 if k else 0),Y-R-wd/2,X+R+wd/2,Y+R+wd/2),outline=cc+(255,),width=int(wd)) if k<2 else d.arc((X-R,Y-R,X+R,Y+R),120,215,fill=cc+(255,),width=int(wd))
    L=L.resize(c.size,Image.LANCZOS); c.alpha_composite(L)
    return recadrer(c, taille)

# ---------- Apparence : l'ordinateur qui s'ouvre et passe au sombre ----------
SC = 0.94; CX_O, CY_O = 262, 322
PITCH,YAW=-0.36,0.36
def cam(p):
    x,y,z=p
    c,s=math.cos(YAW),math.sin(YAW); x,z=x*c+z*s,-x*s+z*c
    c,s=math.cos(PITCH),math.sin(PITCH); y,z=y*c-z*s,y*s+z*c
    k=FOC/(FOC+z)*SC
    return ((CX_O+x*k)*S,(CY_O-y*k)*S)
def rond(x0,x1,v0,v1,r,n=7):
    pts=[]
    for cx,cv,a0 in ((x1-r,v1-r,0),(x0+r,v1-r,90),(x0+r,v0+r,180),(x1-r,v0+r,270)):
        for i in range(n+1):
            t=math.radians(a0+90*i/n); pts.append((cx+r*math.cos(t),cv+r*math.sin(t)))
    return pts
def hull(P):
    P=sorted(set(P))
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=0: h.pop()
            h.append(p)
        return h[:-1]
    return half(P)+half(P[::-1])
def degrade(w,h,a,b):
    g=Image.linear_gradient("L").resize((w,h))
    return Image.composite(Image.new("RGB",(w,h),b),Image.new("RGB",(w,h),a),g).convert("RGBA")
W_,H_=900,576
def ui(sombre):
    im=degrade(W_,H_,(30,38,86) if sombre else (176,222,246),(10,12,34) if sombre else (228,244,252))
    d=ImageDraw.Draw(im)
    fond=(34,39,74) if sombre else (255,255,255); cote=(26,30,60) if sombre else (240,243,250)
    ligne=(78,88,140) if sombre else (214,219,234); fort=(225,230,250) if sombre else (40,46,80)
    d.rectangle((0,0,W_,34),fill=(16,19,44) if sombre else (248,250,255))
    d.rounded_rectangle((18,12,118,22),5,fill=fort)
    for i in range(3): d.ellipse((W_-40-i*30,10,W_-26-i*30,24),fill=ligne)
    om=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(om).rounded_rectangle((132,92,778,478),24,fill=(10,16,50,90))
    im.alpha_composite(om.filter(ImageFilter.GaussianBlur(16))); d=ImageDraw.Draw(im)
    d.rounded_rectangle((132,74,768,462),22,fill=fond)
    d.rounded_rectangle((132,74,320,462),22,fill=cote); d.rectangle((290,74,320,462),fill=cote)
    for i,cc in enumerate(((255,95,87),(254,188,46),(40,200,64))): d.ellipse((156+i*30,96,174+i*30,114),fill=cc)
    for i in range(5):
        y=146+i*44
        if i==0: d.rounded_rectangle((150,y-10,302,y+28),10,fill=(46,196,182))
        d.ellipse((164,y,182,y+18),fill=(255,255,255) if i==0 else ligne)
        d.rounded_rectangle((194,y+3,282-(18 if i%2 else 0),y+15),6,fill=(255,255,255) if i==0 else ligne)
    d.rounded_rectangle((352,104,560,128),10,fill=fort)
    for i,cc in enumerate(((46,196,182),(139,92,246),(245,158,11))):
        x=352+i*132; d.rounded_rectangle((x,156,x+116,246),16,fill=cc)
    for i in range(4):
        d.rounded_rectangle((352,278+i*30,736-(120 if i%2 else 20),291+i*30),6,fill=ligne)
    d.rounded_rectangle((630,406,736,440),17,fill=(46,196,182))
    d.rounded_rectangle((262,500,638,560),18,fill=(30,35,68) if sombre else (255,255,255))
    for i,cc in enumerate(((46,196,182),(59,130,246),(245,158,11),(139,92,246),(236,72,153),(34,197,94))):
        d.rounded_rectangle((280+i*59,510,320+i*59,550),11,fill=cc)
    return im
CLAIR,SOMBRE=ui(False),ui(True)
def contenu(w):
    """w : 0 = tout clair, 1 = moitié sombre (balayage diagonal)."""
    if w<=0.001: return CLAIR
    haut=W_+170-(W_+170-W_*0.60)*w; bas=haut-170
    m=Image.new("L",(W_,H_),0); ImageDraw.Draw(m).polygon([(haut,0),(W_+400,0),(W_+400,H_),(bas,H_)],fill=255)
    im=Image.composite(SOMBRE,CLAIR,m); d=ImageDraw.Draw(im)
    d.line([(haut,-5),(bas,H_+5)],fill=(46,196,182),width=9)
    return im
def apparence(p, taille):
    L,d=calque()
    W2,D2,TH,H=165,108,13,212
    o=so(p/0.62); th=math.radians(3+103*o)
    w=so((p-0.45)/0.5)
    # ombre
    om,od=calque()
    od.polygon([cam((x,-12,z)) for x,z in rond(-W2-6,W2+6,-D2-8,D2+6,30)],fill=(30,40,90,70))
    L.alpha_composite(om.filter(ImageFilter.GaussianBlur(9*S))); d=ImageDraw.Draw(L)
    # base
    fp=rond(-W2,W2,-D2,D2,18)
    haut=[cam((x,0,z)) for x,z in fp]; bas=[cam((x*.975,-TH,z*.965)) for x,z in fp]
    d.polygon(hull(haut+bas),fill=(128,136,166,255))
    d.polygon(haut,fill=(204,210,228,255))
    d.line(haut+[haut[0]],fill=(238,241,250,255),width=int(1.6*S))
    def plan(x0,x1,z0,z1,r,col,y=0.4): d.polygon([cam((x,y,z)) for x,z in rond(x0,x1,z0,z1,r,4)],fill=col)
    plan(-142,142,-8,88,8,(168,176,204,255))
    rangs=[[1]*13,[1.6]+[1]*11+[1.4],[1.9]+[1]*10+[2.1],[2.5]+[1]*9+[2.6],[1.3,1.3,1.3,5.6,1.3,1.3,1.6]]
    for j,r in enumerate(rangs):
        z1=84-j*18; z0=z1-14; tot=sum(r); x=-136; u=(272-(len(r)-1)*3.2)/tot
        for k in r:
            plan(x,x+u*k,z0,z1,3,(38,44,76,255),1.0); x+=u*k+3.2
    plan(-55,55,-92,-22,8,(188,195,218,255))
    d.line([cam((x,0.6,z)) for x,z in rond(-55,55,-92,-22,8,4)+[(47,-22)]],fill=(160,168,196,255),width=int(1.2*S))
    plan(-30,30,-D2+1,-D2+7,3,(140,148,178,255),0.8)
    d.line([cam((-118,3,D2-6)),cam((118,3,D2-6))],fill=(70,78,110,255),width=int(9*S))
    # couvercle
    hz,hy=D2-6,4
    ux,uy=-math.cos(th),math.sin(th)          # (z, y) le long du couvercle
    nz,ny=-math.sin(th),-math.cos(th)         # normale côté écran
    def pt(x,r,e=0): return cam((x,hy+uy*r+ny*e,hz+ux*r+nz*e))
    lr=rond(-W2,W2,0,H,16)
    avant=[pt(x,r,4) for x,r in lr]; arriere=[pt(x,r,-4) for x,r in lr]
    d.polygon(hull(avant+arriere),fill=(96,104,136,255))
    q=[pt(-W2+9,H-9,4.2),pt(W2-9,H-9,4.2),pt(W2-9,11,4.2),pt(-W2+9,11,4.2)]
    aire=sum(q[i][0]*q[(i+1)%4][1]-q[(i+1)%4][0]*q[i][1] for i in range(4))
    if aire>0:                                  # on voit l'écran
        d.polygon(avant,fill=(14,16,32,255))
        d.line(avant+[avant[0]],fill=(150,158,188,255),width=int(1.6*S))
        tex=contenu(w).transform((BIG,BIG),Image.PERSPECTIVE,coeffs(q,W_,H_),Image.BICUBIC)
        msk=Image.new("L",(BIG,BIG),0); ImageDraw.Draw(msk).polygon(q,fill=255)
        L.paste(tex,(0,0),msk); d=ImageDraw.Draw(L)
        r_,rd=calque(); rd.polygon([pt(-W2+9,H-9,4.4),pt(-40,H-9,4.4),pt(-W2+9,70,4.4)],fill=(255,255,255,26))
        L.alpha_composite(r_); d=ImageDraw.Draw(L)
        cx,cy=pt(0,H-5,4.5); d.ellipse((cx-2*S,cy-2*S,cx+2*S,cy+2*S),fill=(60,68,110,255))
    else:                                       # dos du couvercle
        d.polygon(arriere,fill=(188,195,220,255))
        d.line(arriere+[arriere[0]],fill=(232,236,248,255),width=int(1.6*S))
        d.polygon([pt(22*math.cos(t/30*6.283),H/2+22*math.sin(t/30*6.283),-4.5) for t in range(30)],fill=(46,196,182,255))
    return reduire(L, taille)

# ---------- Prêt : le logo Pontis P1 sur sa tuile ----------
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
class Vue:
    def __init__(s,yaw,pitch,cx=260,cy=260): s.y,s.p,s.cx,s.cy=yaw,pitch,cx,cy
    def rot(s,p):
        x,y,z=p; c,n=math.cos(s.y),math.sin(s.y); x,z=x*c+z*n,-x*n+z*c
        c,n=math.cos(s.p),math.sin(s.p); y,z=y*c-z*n,y*n+z*c
        return x,y,z
    def __call__(s,p):
        x,y,z=s.rot(p); k=FOC/(FOC+z); return ((s.cx+x*k)*S,(s.cy-y*k)*S)
def sol(L,al=70,w=120,y=440):
    o,d=calque(); d.ellipse(((260-w)*S,(y-13)*S,(260+w)*S,(y+13)*S),fill=(30,40,90,al)); L.alpha_composite(o.filter(ImageFilter.GaussianBlur(9*S)))
def chemin():
    P=[(23,86),(23,17),(54,17)]
    for i in range(1,31): t=-math.pi/2+math.pi*i/30; P.append((54+23*math.cos(t),40+23*math.sin(t)))
    P.append((48,63))
    for i in range(1,21): t=math.pi/2+math.pi*i/20; P.append((48+11*math.cos(t),52+11*math.sin(t)))
    P.append((63,41)); return P
def trait(d,pts,col,w):
    d.line(pts,fill=col,width=int(w),joint="curve")
    for x,y in pts[1:-1]: d.ellipse((x-w/2+1,y-w/2+1,x+w/2-1,y+w/2-1),fill=col)
def pret(p, taille):
    L,d=calque(); sol(L); d=ImageDraw.Draw(L)
    e=so(p/0.85); v=Vue(2*math.pi*(1-e)-0.34*1,-0.12,260,252+30*(1-e))
    face=rond(-130,130,-130,130,62,12); front=v.rot((0,0,-1))[2]<0
    ep=30
    zs=[ep/2-ep*i/14 for i in range(15)]
    if not front: zs=zs[::-1]
    for i,z in enumerate(zs): d.polygon([v((x,y,z)) for x,y in face],fill=mix((14,110,104),(36,168,156),i/14)+(255,))
    z=-ep/2 if front else ep/2
    poly=[v((x,y,z)) for x,y in face]
    g=Image.linear_gradient("L").resize((BIG,BIG)); deg=Image.composite(Image.new("RGB",(BIG,BIG),(30,170,158)),Image.new("RGB",(BIG,BIG),(84,226,208)),g).convert("RGBA")
    m=Image.new("L",(BIG,BIG),0); ImageDraw.Draw(m).polygon(poly,fill=255); L.paste(deg,(0,0),m); d=ImageDraw.Draw(L)
    d.line(poly+[poly[0]],fill=(150,240,228,255),width=2*S)
    k=2.55; s=-1 if not front else 1
    pts=lambda dz,dy: [v(((x-49)*k*s,(51.5-y)*k+dy,z+(dz if front else -dz))) for x,y in chemin()]
    w=8*k*S*FOC/(FOC+v.rot((0,0,z))[2])
    trait(d,pts(-1,-5),(12,96,92,120),w)
    for dz in (-3,-6,-9): trait(d,pts(dz,0),(214,226,240,255),w)
    trait(d,pts(-12,0),(255,255,255,255),w)
    return reduire(L, taille)


# ---------- planches ----------
IMAGES, COLONNES, TAILLE = 32, 8, 360
SCENES = {"langue": langue, "conditions": conditions, "apparence": apparence, "pret": pret}


def planche(nom):
    rangs = (IMAGES + COLONNES - 1) // COLONNES
    out = Image.new("RGBA", (COLONNES * TAILLE, rangs * TAILLE), (0, 0, 0, 0))
    for i in range(IMAGES):
        out.paste(SCENES[nom](i / (IMAGES - 1), TAILLE), ((i % COLONNES) * TAILLE, (i // COLONNES) * TAILLE))
    out.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(SORTIE / f"{nom}.png", optimize=True)


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    for nom in SCENES:
        planche(nom); print(nom, (SORTIE / f"{nom}.png").stat().st_size // 1024, "Ko")
