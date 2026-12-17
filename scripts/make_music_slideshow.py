import cv2,numpy as np,subprocess,sys,os,glob
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2)
G='/usr/share/fonts/truetype/google-fonts/'
DM=[f for f in glob.glob(G+'ofl/dmsans/*.ttf') if 'DMSans[opsz' in f][0]; LO=G+'Lora-Variable.ttf'
CR=(246,239,229);DK=(42,32,27);GD=(168,131,79);TN=(128,94,48)
W,H,TOP,FPS=1080,1920,560,30; PH=H-TOP
def F(p,s,w):
    f=ImageFont.truetype(p,s); a=f.get_variation_axes()
    f.set_variation_by_axes([w if 'eight' in str(x['name']) else min(max(s,x['minimum']),x['maximum']) for x in a]); return f
def wrap(d,t,f,mw):
    out=[]
    for para in t.split('\n'):
        l=''
        for w in para.split():
            if d.textlength((l+' '+w).strip(),font=f)>mw: out.append(l);l=w
            else: l=(l+' '+w).strip()
        out.append(l)
    return out
def bal(d,t,f,mw):
    ls=wrap(d,t,f,mw)
    if '\n' in t or len(ls)<2: return ls
    m=mw
    while m>200 and len(wrap(d,t,f,m-20))==len(ls): m-=20
    return wrap(d,t,f,m)
def header(text,brand,kind):
    im=Image.new('RGB',(W,TOP),CR);d=ImageDraw.Draw(im)
    d.text((W/2,150),' '.join(brand.upper()) if len(brand)<9 else brand.upper(),font=F(DM,28,600),fill=TN,anchor='ma')
    s=74 if kind=='hook' else 62
    while True:
        f=F(LO,s,600); ls=bal(d,text,f,900)
        if len(ls)<=3 and max(d.textlength(l,font=f) for l in ls)<=920 and len(ls)*s*1.22<=300: break
        s-=2
    lh=int(s*1.22); y=205+(310-len(ls)*lh)//2
    for l in ls: d.text((W/2,y),l,font=f,fill=DK,anchor='ma');y+=lh
    d.line((0,TOP-2,W,TOP-2),fill=GD,width=4); return np.array(im)[:,:,::-1].copy()
def photo(path,fix=None,cx=.5):
    im=Image.open(path).convert('RGB')
    if fix: ImageDraw.Draw(im).rectangle(fix,fill='white')
    Z=1.12
    if im.width/im.height>1.15:   # spreadsheet screens: keep whole picture
        bg=im.resize((1,1)).getpixel((0,0)); bg=im.getpixel((4,im.height-int(im.height*.2)))
        c=Image.new('RGB',(int(W*Z),int(PH*Z)),bg); w=int(W*Z); h=int(w*im.height/im.width)
        c.paste(im.resize((w,h),Image.LANCZOS),(0,int((PH*Z-h)*.28))); im=c
    else:
        r=W/PH; w=im.height*r; x=(im.width-w)*cx
        im=im.resize((int(W*Z),int(PH*Z)),Image.LANCZOS,box=(x,0,x+w,im.height))
    return np.array(im)[:,:,::-1].copy()
def endcard(path,fix,name,sub,price,brand,where):
    c=Image.new('RGB',(W,H),CR);d=ImageDraw.Draw(c); im=Image.open(path).convert('RGB')
    if fix: ImageDraw.Draw(im).rectangle(fix,fill='white')
    if im.width/im.height>1.15:
        im=im.resize((900,int(900*im.height/im.width)),Image.LANCZOS); d.rectangle((86,256,994,264+im.height),fill=GD); c.paste(im,(90,260)); y=1010
    else:
        D=660; s=min(im.size); im=im.crop(((im.width-s)//2,(im.height-s)//2,(im.width+s)//2,(im.height+s)//2)).resize((D,D),Image.LANCZOS)
        m=Image.new('L',(D*2,D*2),0);ImageDraw.Draw(m).ellipse((0,0,D*2,D*2),fill=255)
        d.ellipse((204,244,876,916),fill=GD); c.paste(im,(210,250),m.resize((D,D))); y=980
    d.text((W/2,y),brand.upper(),font=F(DM,32,600),fill=TN,anchor='ma'); y+=60
    s=68
    while len(wrap(d,name,F(LO,s,700),900))>2: s-=2
    for l in wrap(d,name,F(LO,s,700),900): d.text((W/2,y),l,font=F(LO,s,700),fill=DK,anchor='ma'); y+=int(s*1.22)
    y+=14; d.text((W/2,y),sub,font=F(DM,38,400),fill=DK,anchor='ma'); y+=66
    d.text((W/2,y),price,font=F(DM,48,700),fill=DK,anchor='ma'); y+=96
    f=F(DM,38,600); w=d.textlength(where,font=f)/2+50
    d.rounded_rectangle((W/2-w,y,W/2+w,y+88),44,fill=DK); d.text((W/2,y+44),where,font=f,fill='white',anchor='mm')
    return np.array(c)[:,:,::-1].copy()
def make(out,brand,hook,bul,photos,name,sub,price,where,track,start,bpm):
    """track: audio file, start: second to begin at, bpm: its tempo (cuts land on the beat)"""
    sc=min((m*60/bpm for m in (1,2,3,4)),key=lambda x:abs(x-1.35)); T=sc*10; tot=int(T*FPS)
    P=[photo(*p) if isinstance(p,tuple) else photo(p) for p in photos]; assert len(P)==8,len(P)
    e0=photos[0]
    E=endcard(e0 if isinstance(e0,str) else e0[0],None if isinstance(e0,str) else (e0[1] if len(e0)>1 else None),name,sub,price,brand,where)
    HD=[header(hook,brand,'hook')]+[header(x,brand,'b') for x in bul]
    af=f'aresample=44100,loudnorm=I=-15:TP=-1.5:LRA=11,afade=t=in:d=0.12,afade=t=out:st={T-1.4:.3f}:d=1.4'
    ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-ss',f'{start:.3f}','-t',f'{T:.3f}','-i',track,'-map','0:v','-map','1:a','-af',af,'-ar','44100','-ac','2','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    fr=np.empty((H,W,3),np.uint8)
    for n in range(tot):
        q=n/FPS/sc; k=int(q)
        if k>=8:
            x=min(1,(q-8)/.25); ff.stdin.write((E if x>=1 else cv2.addWeighted(E,x,fr,1-x,0)).tobytes()); continue
        u=q%1; p=P[k]; z=(1.12-.10*u) if k%2 else (1.02+.10*u)
        s=z/1.12; M=np.float32([[s,0,(W-W*z)/2],[0,s,(PH-PH*z)/2]])
        fr[TOP:]=cv2.warpAffine(p,M,(W,PH),flags=cv2.INTER_LINEAR)
        fr[:TOP]=HD[0 if k<2 else 1+(k-2)//2]
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); assert ff.wait()==0; return T
