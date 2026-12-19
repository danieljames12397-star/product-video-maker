"""Contact sheet of every photo for some products, labelled with refs (c3 / s5):
python3 lumiva_auto/photos.py 05 18 22   -> lumiva_auto/review/photos.jpg  (then view it)"""
import sys,glob,os,hashlib
from PIL import Image,ImageDraw
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(H)
rows=[]
for p in sys.argv[1:]:
    fs=[('c',f) for f in sorted(glob.glob(f'{R}/assets/lumiva/p{p}/carousel_0*.jpg'))]+[('s',f) for f in sorted(glob.glob(f'{R}/assets/lumiva/src/p{p}_*.jpg'))]
    seen=set(); c=[]
    for k,f in fs:
        h=hashlib.md5(Image.open(f).convert('L').resize((16,16)).tobytes()).hexdigest()
        if h in seen: continue
        seen.add(h); c.append((k+str(int(f[-6:-4])),f))
    rows.append((p,c))
W=170; n=max(len(c) for _,c in rows)
S=Image.new('RGB',(W*(n+1),W*len(rows)),'white'); d=ImageDraw.Draw(S)
for r,(p,c) in enumerate(rows):
    d.text((8,r*W+70),'p'+p,fill='black')
    for i,(ref,f) in enumerate(c):
        S.paste(Image.open(f).convert('RGB').resize((W-6,W-6)),(W*(i+1),r*W)); d.rectangle((W*(i+1),r*W,W*(i+1)+40,r*W+18),fill='white'); d.text((W*(i+1)+3,r*W+3),ref,fill='red')
os.makedirs(f'{H}/review',exist_ok=True); S.save(f'{H}/review/photos.jpg',quality=82); print('lumiva_auto/review/photos.jpg')
