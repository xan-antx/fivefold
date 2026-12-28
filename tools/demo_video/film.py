"""Puts the pictures, camera moves, subtitles and voice together. python film.py [still times... | full]"""
import json,math,subprocess,sys,wave
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from script import LINES
W,H,FPS,S=1920,1080,30,2.5
P=json.load(open("shots/places.json")); LEN=json.load(open("lengths.json")); SUB={i:s.split("|") for i,s,_ in LINES}
ease=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(min(1,max(0,x)))
pop=lambda x:1-(1-min(1,max(0,x)))**3
# ---- when each line starts
GAP={"i1":.55,"i2":.25,"i3":.3,"t1":.75,"s1":.55,"s2":.45,"s5":.45,"s6":.4,"m1":1.0,"m2":.75,"g1":.8,"a0":1.5,"a1":.6,"a2":.4,"a3":.28,"a4":.28,"a5":.28,"a6":.28,"a7":.5,"a8":.4,"a9":.5,"a10":.45,"l1":.8,"l2":.9,"b1":.9,"b2":.45,"b3":.45,"u1":.85,"u2":.45,"u3":.5,"e1":1.0,"e2":.35,"e3":.6}
T,t={}, 0.0
for i,_,_ in LINES: t+=GAP.get(i,.35); T[i]=t; t+=LEN[i]
END=t+2.4; E=lambda i:T[i]+LEN[i]
def r(state,name,pad=0,dy=0):
    x,y,w,h=P[state][name]; return (x-pad,y-pad+dy,w+2*pad,h+2*pad)
def join(*rs): x=min(a[0] for a in rs); y=min(a[1] for a in rs); return (x,y,max(a[0]+a[2] for a in rs)-x,max(a[1]+a[3] for a in rs)-y)
FULL=(0,0,1536,864)
def cam(rect,most=2.25,fill=.86):
    """The part of the page to show, so that `rect` sits in the middle of the free area above the subtitles."""
    if rect is FULL: return FULL
    x,y,w,h=rect; z=min(most,1536*fill/w,864*.70/h); z=max(1,z); cw,ch=1536/z,864/z
    cx=x+w/2; cy=y+h/2; left=min(max(0,cx-cw/2),1536-cw); top=max(0,cy-ch*.43); return (left,top,cw,ch)
TEXT3=(1163,462,326,46)
# ---- scenes: pictures (time, name), camera (time, part), light (from, to, box), pointer (time, x, y), clicks
sc=[]
def scene(a,**k): sc.append(dict(a=a,**k))
cx=lambda q:(q[0]+q[2]/2,q[1]+q[3]/2)
scene(0,kind="intro")
A=T["t1"]-.45; row=r("today","row"); B=T["s1"]
scene(A,step=0,pics=[(A,"today"),(B+.62,"today_pick")],cams=[(A,FULL),(T["t1"]+.9,cam(r("today","head"),1.5)),(T["t2"]-.1,cam(r("today","head"),1.5)),(T["t2"]+1.0,cam(join(r("today","list")),1.75)),(B-.35,cam(join(r("today","list")),1.75)),(B+.55,FULL)],
  light=[(T["t1"]+1.0,E("t1")+.1,r("today","counts",6)),(T["t2"]+1.5,E("t2")+.1,(845,206,75,601))],mouse=[(B-.5,1000,700),(B+.45,*cx((400,328,300,61))),(B+.85,560,360),(B+1.35,*cx(r("today_pick","open")))],clicks=[B+.55,B+1.5])
A=B+1.7; m=T["m1"]
scene(A,step=1,pics=[(A,"stock")],cams=[(A,FULL),(A+1.3,cam((1144,210,364,300),2.2)),(T["s5"]-.2,cam((1144,210,364,300),2.2)),(T["s5"]+.9,cam(r("stock","chart"),1.7)),(T["s6"]-.2,cam(r("stock","chart"),1.75)),(T["s6"]+.9,cam((244,1000,1264,360),1.3)),(m-.75,cam((244,1000,1264,360),1.32)),(m+.15,cam((1144,430,364,376),1.9))],
  light=[(A+1.2,T["s2"]-.05,r("stock","act",6)),(T["s2"],T["s3"]-.05,r("stock","lose",5)),(T["s3"],T["s4"]-.05,(1155,460,344,50)),(T["s4"],E("s4")+.15,r("stock","make",5)),(T["s5"]+2.0,E("s5")+.2,(930,300,190,225)),(T["s6"]+1.0,T["s6"]+LEN["s6"]*.62,r("stock","good",6)),(T["s6"]+LEN["s6"]*.62+.02,E("s6")+.25,r("stock","watch",6))],
  mouse=[(m-.4,1240,560),(m+.35,*cx(r("stock","bought")))],clicks=[m+.5])
A2=m+.62
scene(A2,step=2,cut=True,pics=[(A2,"dialog")],cams=[(A2,cam((1144,430,364,376),1.9)),(A2+.75,cam(r("dialog","dialog"),1.7)),(A2+3,cam(r("dialog","dialog"),1.75))],light=[],mouse=[(A2,*cx(r("stock","bought"))),(A2+1.0,*cx(r("dialog","save")))],clicks=[A2+1.35])
A=A2+1.5
scene(A,step=2,pics=[(A,"mine")],cams=[(A,FULL),(T["m2"]-.1,FULL),(T["m2"]+.9,cam(r("mine","safety"),1.9)),(E("m2")+.4,cam(r("mine","safety"),1.95))],light=[(T["m2"]+.7,E("m2")+.3,r("mine","safety",4))],mouse=[],clicks=[])
A=T["g1"]-.45
scene(A,step=2,pics=[(A,"telegram"),(T["g1"]+2.55,"telegram_sbi")],cams=[(A,FULL),(A+.35,FULL),(A+1.4,cam((265,180,470,670),1.32)),(A+4.6,cam((265,180,470,670),1.36))],light=[(T["g1"]+.7,T["g1"]+2.0,r("telegram","phone",2))],mouse=[(T["g1"]+1.4,700,640),(T["g1"]+2.3,*cx(r("telegram","sbi")))],clicks=[T["g1"]+2.45])
A=T["a0"]-.45; sig=r("agents0","map",10); left=r("agents0","signals",8)
scene(A,step=3,pics=[(A,"agents0"),(T["a3"]-.1,"agents1"),(T["a4"]-.1,"agents2"),(T["a5"]-.1,"agents3"),(T["a6"]-.1,"agents4"),(T["a7"]-.1,"agents0"),(T["a9"]-.15,"agents3"),(T["a10"]-.1,"agents0")],
  cams=[(A,FULL),(T["a1"]-.2,FULL),(T["a1"]+.9,cam(sig,1.25)),(T["a2"]-.3,cam(sig,1.25)),(T["a2"]+.6,cam(left,1.7)),(T["a7"]-.2,cam(left,1.72)),(T["a7"]+.8,cam(r("agents0","verdict"),2.2)),(T["a9"]-.3,cam(r("agents0","verdict"),2.25)),(T["a9"]+.7,cam((269,555,900,250),1.65)),(T["a10"]-.25,cam((269,555,900,250),1.68)),(T["a10"]+.8,cam((269,361,1214,600),1.2))],
  light=[(T["a0"]+1.2,E("a0")+.15,r("agents0","menu",4)),*[(T[f"a{i+2}"],(T[f"a{i+3}"]-.1),r("agents0",f"agent{i}",3)) for i in range(5)],(T["a7"]+.9,T["a8"]-.05,r("agents0","sum",9)),(T["a8"]+.1,E("a8")+.2,r("agents0","verdict",5)),(T["a9"]+.4,E("a9")+.2,r("agents0","agent3",3))],mouse=[],clicks=[])
A=T["l1"]-.45; sw=(r("lab","stop")[0]+15,r("lab","stop")[1]+9); L=E("l1")+.35
scene(A,step=4,pics=[(A,"lab"),(L+.1,"lab_off")],cams=[(A,FULL),(A+.7,FULL),(A+1.9,cam(r("lab","agents"),1.45)),(L+.35,cam(r("lab","agents"),1.5)),(L+1.3,cam((593,355,890,250),1.6)),(E("l2")+.5,cam((593,355,890,250),1.64))],
  light=[(T["l1"]+2.2,L+.45,(280,636,300,38)),(T["l2"]+.75,T["l2"]+LEN["l2"]*.55,r("lab","return",7)),(T["l2"]+LEN["l2"]*.55+.02,E("l2")+.3,r("lab","fall",7))],mouse=[(T["l1"]+1.6,800,760),(L-.25,*sw)],clicks=[L])
A=T["b1"]-.45; big=(269,350,1214,400)
scene(A,step=5,pics=[(A,"past")],wipe=(T["b1"]+.2,T["b1"]+3.6,"past_empty",r("past","growth")),cams=[(A,FULL),(A+.4,FULL),(A+1.5,cam(big,1.18)),(T["b2"]-.2,cam(big,1.18)),(T["b2"]+.8,cam((262,352,600,150),1.95)),(T["b3"]-.25,cam((262,352,600,150),1.98)),(T["b3"]+.7,cam((880,352,600,150),1.95)),(E("b3")+.5,cam((880,352,600,150),1.98))],
  light=[(T["b2"]+.3,T["b2"]+LEN["b2"]*.45,(262,352,250,76)),(T["b2"]+LEN["b2"]*.5,E("b2")+.1,(585,352,250,76)),(T["b3"]+.3,T["b3"]+LEN["b3"]*.6,(1194,352,250,76)),(T["b3"]+LEN["b3"]*.62,E("b3")+.25,(890,352,250,76))],mouse=[],clicks=[])
A=T["u1"]-.45
scene(A,step=5,pics=[(A,"unseen")],cams=[(A,FULL),(A+.8,FULL),(A+2.0,cam((265,250,820,110),1.6)),(T["u2"]-.25,cam((265,250,820,110),1.64)),(T["u2"]+.8,cam(r("unseen","return",8),2.0)),(T["u2"]+LEN["u2"]*.66,cam(r("unseen","return",8),2.02)),(T["u2"]+LEN["u2"]*.66+.9,cam(r("unseen","fall",8),2.0)),(T["u3"]-.2,cam(r("unseen","fall",8),2.02)),(T["u3"]+.9,cam((269,495,720,171),1.75)),(E("u3")+.5,cam((269,495,720,171),1.78))],
  light=[(T["u2"]+.4,T["u2"]+LEN["u2"]*.7,r("unseen","return",8)),(T["u2"]+LEN["u2"]*.7+.35,E("u2")+.2,r("unseen","fall",8)),(T["u3"]+.6,E("u3")+.3,r("unseen","met",10))],mouse=[],clicks=[])
scene(T["e1"]-.5,kind="end")
# ---- drawing
@lru_cache(4)
def shot(name):
    im=Image.open(f"shots/{name}.png").convert("RGB"); need=1700*5//2
    if im.height<need:
        full=Image.new("RGB",(im.width,need)); full.paste(im,(0,0)); full.paste(im.crop((0,im.height-4,im.width,im.height-2)).resize((im.width,need-im.height)),(0,im.height)); im=full
    return im
@lru_cache(200)
def art(name): return Image.open(f"art/{name}.png").convert("RGBA")
def put(im,name,x,y,a=1,z=1,blur=0):
    """Draws a picture with its middle at x, y."""
    if a<=.01 or z<=.02: return
    p=art(name)
    if abs(z-1)>.002: p=p.resize((max(1,round(p.width*z)),max(1,round(p.height*z))),Image.LANCZOS)
    if a<.995: p=p.copy(); p.putalpha(p.getchannel("A").point(lambda v:int(v*a)))
    im.paste(p,(round(x-p.width/2),round(y-p.height/2)),p)
def camera(c,t):
    if t<=c[0][0]: return c[0][1]
    for (t0,a),(t1,b) in zip(c,c[1:]):
        if t<t1: k=ease((t-t0)/(t1-t0)); return tuple(p+(q-p)*k for p,q in zip(a,b))
    return c[-1][1]
def view(im,c): x,y,w,h=c; return im.resize((W,H),Image.BICUBIC if w<1500 else Image.LANCZOS,box=(x*S,y*S,min(im.width,(x+w)*S),(y+h)*S),reducing_gap=None)
def page(s,t):
    c=camera(s["cams"],t); names=[(a,n) for a,n in s["pics"] if a<=t] or s["pics"][:1]; im=view(shot(names[-1][1]),c)
    k=(t-names[-1][0])/.3
    if len(names)>1 and k<1: im=Image.blend(view(shot(names[-2][1]),c),im,ease(k))
    z=W/c[2]; at=lambda x,y:((x-c[0])*z,(y-c[1])*z)
    if "wipe" in s and t<s["wipe"][1]:
        a,b,name,g=s["wipe"]; edge=at(g[0]+(g[2]-52)*ease((t-a)/(b-a))**.8,g[1]); foot=at(g[0]+g[2]-52,g[1]+g[3]); old=view(shot(name),c)
        if edge[0]<foot[0]: q=(int(edge[0]),max(0,int(edge[1])),int(foot[0]),min(H,int(foot[1]))); im.paste(old.crop(q),q[:2])
    for a,b,box in s["light"]:
        k=min(ease((t-a)/.28),ease((b+.22-t)/.22))
        if k>.01:
            x,y=at(box[0],box[1]); x2,y2=at(box[0]+box[2],box[1]+box[3]); q=(x,y,x2,y2); m=Image.new("L",(W//2,H//2),int(128*k)); ImageDraw.Draw(m).rounded_rectangle([v/2 for v in q],10*z/2,fill=0)
            im.paste((3,6,10),(0,0),m.resize((W,H),Image.BILINEAR)); o=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(o).rounded_rectangle(q,10*z,outline=(94,234,212,int(255*k)),width=4); im.paste(o,(0,0),o)
    m=s["mouse"]
    if m and m[0][0]-.2<t<max(m[-1][0],max(s["clicks"],default=0))+.7:
        x,y=camera([(a,(b,d)) for a,b,d in m],t); x,y=at(x,y)
        for q in s["clicks"]:
            k=(t-q)/.45
            if 0<=k<1: o=Image.new("RGBA",(W,H),(0,0,0,0)); rr=12+46*pop(k); ImageDraw.Draw(o).ellipse((x-rr,y-rr,x+rr,y+rr),outline=(94,234,212,int(255*(1-k))),width=6); im.paste(o,(0,0),o)
        press=min([abs(t-q) for q in s["clicks"]] or [9]); zz=.84 if press<.09 else 1; a=min(1,(t-m[0][0]+.2)/.2)
        o=Image.new("RGBA",(200,240),(0,0,0,0)); pts=[(20,14),(20,118),(46,94),(64,136),(84,127),(66,87),(102,85)]; d=ImageDraw.Draw(o); d.polygon([(u+5,v+7) for u,v in pts],fill=(0,0,0,110)); o=o.filter(ImageFilter.GaussianBlur(4)); d=ImageDraw.Draw(o); d.polygon(pts,fill=(255,255,255,255)); d.line(pts+pts[:1],fill=(12,18,26,255),width=5,joint="curve")
        q=.52*zz; o=o.resize((round(200*q),round(240*q)),Image.LANCZOS)
        if a<1: o.putalpha(o.getchannel("A").point(lambda v:int(v*max(0,a))))
        im.paste(o,(round(x-20*q),round(y-14*q)),o)
    return im
@lru_cache(1)
def ground():
    y,x=np.mgrid[0:H+160,0:W+240].astype(np.float32); g=np.zeros((H+160,W+240,3),np.float32)+np.array([7,11,17],np.float32)
    for px,py,size,col in ((420,250,760,(16,64,62)),(1720,1000,820,(38,30,84))): g+=np.exp(-(((x-px)**2+(y-py)**2)/(2*(size/2)**2)))[...,None]*np.array(col,np.float32)*.75
    g+=np.random.default_rng(1).normal(0,1.1,g.shape[:2])[...,None]; im=Image.fromarray(np.clip(g,0,255).astype(np.uint8)); d=ImageDraw.Draw(im,"RGBA"); rng=np.random.default_rng(7); v=900.0
    for i in range(70):
        o=v; v+=float(rng.normal(-7,34)); hi,lo=min(o,v)-float(rng.uniform(6,34)),max(o,v)+float(rng.uniform(6,34)); X=i*32+10; col=(52,211,153,26) if v<o else (251,113,133,24); d.line((X+8,hi,X+8,lo),fill=col,width=2); d.rectangle((X,min(o,v),X+16,max(o,v)+2),fill=col)
    return im
def back(t): dx=120+90*math.sin(t/9); dy=80+50*math.cos(t/11); return ground().transform((W,H),Image.AFFINE,(1,0,dx,0,1,dy),Image.BILINEAR)
def intro(t):
    im=back(t); a,b,c=T["i1"],T["i2"],T["i3"]; out=1-ease((t-(c-.15))/.4); dim=1-.72*ease((t-b)/.4)
    for n,(x,y,at) in enumerate(((620,290,a-.25),(1290,450,a+.35),(760,620,a+.95))): k=pop((t-at)/.4); put(im,f"tip{n+1}",x,y+60*(1-k)-120*(1-out),k*dim*out,.86+.14*k)
    for n,(x,y) in enumerate(((560,430),(960,270),(1370,560))): k=pop((t-(b+.35+.42*n))/.32); put(im,f"ask{n}",x,y-120*(1-out),k*out,.7+.3*k)
    k=pop((t-(c+.1))/.6); put(im,"logo",W/2,330+40*(1-k),k,.8+.2*k); k=pop((t-(c+1.0))/.5); put(im,"tag",W/2,480+24*(1-k),k)
    for n in range(10):
        k=pop((t-(c+2.1+.09*n))/.35); xs=[330,650,970,1300,1610]; put(im,f"chip{n}",xs[n%5]-6,640+n//5*96+30*(1-k),k,.8+.2*k)
    return im
def end(t):
    im=back(t); a,b,c=T["e1"],T["e2"],T["e3"]; go=1-ease((t-(b-.2))/.35); k=pop((t-(a+.2))/.45); put(im,"not",W/2,430,k*go,.9+.1*k)
    cut=ease((t-(a+1.5))/.45)
    if cut>0 and go>.02:
        o=Image.new("RGBA",(W,H),(0,0,0,0)); w=art("not").width-40; ImageDraw.Draw(o).line((W/2-w/2,440,W/2-w/2+w*cut,440),fill=(251,113,133,int(255*go)),width=12); im.paste(o,(0,0),o)
    go=1-ease((t-(c-.35))/.35); k=pop((t-(b-.05))/.4); put(im,"aim",W/2,235,k*go); k=pop((t-(b+.55))/.45); put(im,"yes1",W/2,350+30*(1-k),k*go); k=pop((t-(b+1.35))/.45); put(im,"yes2",W/2,485+30*(1-k),k*go); k=pop((t-(b+2.5))/.45); put(im,"three",W/2,650+24*(1-k),k*go)
    k=pop((t-c)/.55); put(im,"logo",W/2,300,k,.85+.15*k); k=pop((t-(c+.6))/.45); put(im,"tag",W/2,450,k); k=pop((t-(c+1.4))/.5); put(im,"by",W/2,660,k)
    return im
def body(s,t): return intro(t) if s.get("kind")=="intro" else end(t) if s.get("kind")=="end" else page(s,t)
SLIDE=.6
def breaks(i):
    """When each subtitle of a line starts: the guess from the number of letters, moved to the nearest real pause in the voice."""
    parts=SUB[i]; w=wave.open(f"{i}.wav"); d=np.abs(np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(np.float32)/32768); step=240; level=np.array([d[k:k+step].max() for k in range(0,len(d),step)]); quiet=level<.03
    gaps=[]; a=None
    for k,q in enumerate([*quiet,False]):
        if q and a is None: a=k
        if not q and a is not None:
            if k-a>=5 and a>8: gaps.append((a/100,k/100))
            a=None
    out=[0.0]; total=sum(len(p) for p in parts); n=0
    for q in parts[:-1]:
        n+=len(q); guess=LEN[i]*n/total; near=[g for g in gaps if abs(g[1]-guess)<.75 and g[1]>out[-1]+.4]
        out.append(max(near,key=lambda g:(g[1]-g[0])-.25*abs(g[1]-guess))[1]-.04 if near else guess)
    return out
STARTS={i:breaks(i) for i in SUB}
STARTS["u1"][1]=2.58  # no pause here, set by hand
def subtitle(t):
    for i,parts in SUB.items():
        if T[i]-.05<=t<E(i)+.22:
            for n,p in enumerate(parts):
                a=T[i]+STARTS[i][n]; b=T[i]+STARTS[i][n+1] if n+1<len(parts) else E(i)
                last=n==len(parts)-1; stop=E(i)+.22 if last else b
                if a-.05<=t<stop: k=min(1,(t-a+.05)/.14) if n==0 else 1; return f"sub_{i}_{n}",k*(min(1,(stop-t)/.12) if last else 1)
def frame(t):
    n=max(i for i,s in enumerate(sc) if s["a"]<=t+1e-6); s=sc[n]; im=body(s,t); k=(t-s["a"])/SLIDE
    if n and not s.get("cut") and k<1:  # the new page slides over the old one
        k=ease(k); old=body(sc[n-1],t); base=Image.new("RGB",(W,H),(4,7,11)); base.paste(old.point(lambda v:int(v*(1-.55*k))),(round(-W*.28*k),0)); x=round(W*(1-k)); base.paste(im,(x,0))
        if x>0: sh=Image.linear_gradient("L").rotate(90).resize((60,H)).point(lambda v:v*150//255); base.paste((0,0,0),(x-60,0),sh)
        im=base
    if "step" in s: put(im,f"steps{s['step']}",W/2,1040,1 if n>1 else ease((t-s["a"])/.5))
    q=subtitle(t)
    if q: put(im,q[0],W/2,952 if "step" in s else 960,q[1])
    f=min(1,t/.4,(END-t)/.7); return im if f>=1 else im.point(lambda v:int(v*max(0,f)))
def part(job):
    n,a,b=job; p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p",f"part{n}.mp4"],stdin=subprocess.PIPE)
    for i in range(a,b): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); return p.wait()
def sound():
    sr=24000; x=np.zeros(int(END*sr)+sr,np.float32)
    for i in T: w=wave.open(f"{i}.wav"); d=np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(np.float32)/32768; f=np.minimum(1,np.minimum(np.arange(len(d))/240,np.arange(len(d))[::-1]/600)); j=int(T[i]*sr); x[j:j+len(d)]+=d*f
    w=wave.open("voice.wav","wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x,-1,1)*32000).astype("<i2").tobytes()); w.close()
if __name__=="__main__":
    print("length",round(END,1),"intro ends",round(sc[1]["a"],1))
    if sys.argv[1]!="full":
        for t in map(float,sys.argv[1:]): frame(t).save(f"still_{t}.png")
    else:
        n=int(END*FPS); k=24; jobs=[(i,n*i//k,n*(i+1)//k) for i in range(k)]; sound()
        only=[int(q) for q in sys.argv[2:]]  # for example: film.py full 19 draws only piece 19 again
        with ProcessPoolExecutor(7) as pool: assert not any(pool.map(part,[q for q in jobs if not only or q[0] in only]))
        Path("parts.txt").write_text("".join(f"file 'part{i}.mp4'\n" for i in range(k)))
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i","parts.txt","-i","voice.wav","-af","highpass=f=60,equalizer=f=130:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000","-c:v","libx264","-preset","slow","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ac","2","-t",f"{END:.2f}","-movflags","+faststart","final.mp4"],check=True); print("done")
