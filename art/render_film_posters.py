"""Render the 80×88 posters from 52ddf46 beside this script for comparison.

The current EIGA artwork lives in site/assets and is edited as indexed PNGs.
"""
from pathlib import Path
from random import Random
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
W, H = 80, 88
r = Random(524)
def scene(waterline, bands):
    global im, d
    im = Image.new('RGB',(W,H),bands[-1])
    d = ImageDraw.Draw(im)
    for y in range(waterline):
        band = y * (len(bands)-1) / waterline
        level = int(band)
        frac = band - level
        for x in range(W):
            d.point((x,y), bands[level + (((0,2),(3,1))[y%2][x%2]/4 < frac)])
def poly(pts,c): d.polygon(pts, fill=c)
def box(coords,c): d.rectangle(coords, fill=c)
def line(pts,c,w=1): d.line(pts,fill=c,width=w)
def moon(x,y,n,c):
    d.ellipse((x-n,y-n,x+n,y+n),fill=c)
def sparks(count,limit,colors):
    for i in range(count):
        x,y=r.randrange(2,78),r.randrange(2,limit)
        d.point((x,y), colors[i%len(colors)])
def ripples(start,colors,num=40):
    for i in range(num):
        x,y=r.randrange(0,80),r.randrange(start,88)
        line((x,y,min(79,x+r.randint(1,8)),y),colors[i%len(colors)])
def save(name): im.save(OUT / ('film-pixel-'+name+'.png'),optimize=True)

# The harbor at daybreak: hills, town roofline, signal flags, reflected sun.
scene(57,['#6e5575','#bb7775','#e7aa83','#f7c68b'])
moon(56,29,12,'#ffdc9a')
poly([(0,46),(11,39),(19,41),(31,35),(42,43),(54,49),(68,43),(79,42),(79,59),(0,59)],'#9e6671')
poly([(0,51),(8,45),(14,47),(19,42),(26,46),(35,51),(46,56),(61,51),(75,48),(79,47),(79,61),(0,61)],'#645470')
box((0,56,79,87),'#4c637b')
ripples(57,['#5c7887','#806e7e','#879198'])
for y,x,k in [(58,52,14),(60,54,9),(63,48,21),(67,54,14),(72,48,16),(77,56,14),(84,48,13)]:
    line((x,y,x+k,y),'#c89a83')
for x,y,w in [(1,49,8),(11,51,6),(22,51,9),(33,54,6),(65,52,7),(74,49,6)]:
    poly([(x,y),(x+w//2,y-4),(x+w,y),(x+w,y+6),(x,y+6)],'#534859')
    d.point((x+w//2,y+2),'#d9a481')
line((8,16,8,76),'#373346',2)
line((7,17,49,8),'#5e4356')
poly([(11,17),(19,15),(19,23),(11,23)],'#e1b6a0')
poly([(21,15),(28,13),(28,21),(21,21)],'#9c434e')
poly([(31,12),(38,11),(38,18),(31,18)],'#efc37e')
poly([(22,69),(39,69),(35,73),(26,73)],'#332f44')
poly([(29,68),(29,59),(33,68)],'#efd6a6')
save('harbor')

# Rooftops from a flight above a coastal town.
scene(58,['#211833','#372846','#633e65','#a85872'])
sparks(88,59,['#735678','#ad7784','#e3aa92'])
moon(62,23,14,'#ffcf97')
moon(67,19,12,'#513455')
for x,y,w,c in [(0,51,17,'#553756'),(15,58,12,'#67475d'),(26,55,18,'#573b5a'),(45,60,15,'#69455d'),(61,54,18,'#4b354f')]:
    poly([(x,y),(x+w//2,y-8),(x+w,y),(x+w,87),(x,87)],c)
for x,y,w in [(0,68,18),(15,72,22),(34,67,15),(48,75,18),(61,70,19)]:
    poly([(x,y),(x+w//2,y-8),(x+w,y),(x+w,87),(x,87)],'#252238')
    line((x,y,x+w//2,y-8,x+w,y),'#886171')
    for wx in range(x+4,min(x+w-2,78),5):
        for wy in (y+3,y+10):
            if wy < 88 and r.random()>.3: box((wx,wy,wx+1,wy+2),'#ecae82')
poly([(20,48),(25,43),(31,44),(33,47),(25,50)],'#cf986f')
line((27,46,55,32),'#eac58b',2)
poly([(41,34),(42,30),(46,26),(50,26),(52,29),(49,33),(51,37),(46,39),(40,37)],'#221c32')
poly([(42,29),(37,28),(33,30),(30,28),(38,25),(43,27)],'#ce6878')
d.point((60,38),'#ffe2a0')
save('broom')

# Flooded railway: reflections, distant headlight and sleeper geometry.
scene(48,['#16293e','#26455c','#647381','#e0ad87'])
moon(64,22,8,'#f7c68e')
poly([(0,44),(10,36),(19,40),(31,37),(42,48),(0,51)],'#344c62')
poly([(43,48),(54,42),(66,37),(79,40),(79,49)],'#4d5a68')
box((0,49,79,87),'#254858')
for y in range(49,88):
    if y%3==0: line((0,y,79,y),'#2c525e')
ripples(51,['#3e6672','#61757b','#9a867d','#406273'],62)
for y in (51,54,57,61,65,70,76,83):
    line((63-(y-48)//5,y,65+(y-48)//4,y),'#d79e81')
for x in (11,70):
    line((x,37,x,66),'#203647',2); line((x-3,38,x+4,38),'#2d4551')
line((2,37,11,38,34,41,52,40,70,38,79,37),'#34495b')
for y in (55,58,61,65,71,78,86):
    t=(y-51)//2; line((39-t,y,43+t,y),'#456674',2)
line((40,52,18,87),'#a0a59c',2); line((43,52,64,87),'#a0a59c',2)
box((35,45,47,53),'#35394a')
box((36,45,46,48),'#8e7778')
box((38,47,40,48),'#dfae82'); box((43,47,45,48),'#dfae82')
d.point((39,51),'#ffe2a0'); d.point((45,51),'#ffe2a0')
save('rail')

# Long-gradient twilight over a lake, with a fine stepped comet tail.
scene(61,['#222449','#3e3c73','#735b92','#bd7799','#efa79e'])
sparks(110,53,['#8f82ad','#b29bc6','#e3b1c6'])
poly([(10,49),(25,34),(79,8),(36,36)],'#8369a7')
poly([(13,49),(28,34),(73,10),(37,36)],'#c987ac')
poly([(12,50),(29,35),(66,15),(36,37)],'#ffd6c6')
line((58,20,57,30,48,37,36,44,18,58),'#6ea9cd')
line((21,48,18,52,14,53),'#fff2cb')
for x,y in [(25,27),(55,10),(50,49),(6,19),(62,38)]:
    line((x-2,y,x+2,y),'#e9bfd2'); line((x,y-2,x,y+2),'#e9bfd2')
poly([(0,53),(10,49),(19,51),(29,47),(41,53),(54,55),(65,52),(79,45),(79,64),(0,64)],'#47466d')
poly([(0,60),(12,55),(26,57),(39,61),(51,59),(66,60),(79,54),(79,65),(0,66)],'#303850')
box((0,64,79,87),'#353951')
ripples(65,['#4b4c72','#665784','#976c93','#bf8298'],60)
for x,y in [(5,63),(12,62),(50,62),(59,61),(60,62),(73,59),(77,58)]:
    d.point((x,y),'#ffd5a0')
save('comet')

# A warm narrow street, layered eaves, lanterns and damp paving.
scene(60,['#281d3d','#472a4c','#823c59','#c65d63'])
sparks(36,47,['#9f647b','#c28590','#e8a6a0'])
poly([(0,38),(29,50),(41,60),(41,87),(0,87)],'#382440')
poly([(79,28),(54,43),(42,61),(42,87),(79,87)],'#32213a')
poly([(22,87),(42,59),(57,87)],'#75475d')
for y in (66,70,76,84):
    span=(y-58)//2
    line((42-span,y,42+span,y),'#b16872')
for x,y,xt,yt in [(0,33,30,49),(0,46,23,58),(0,54,15,61),(79,24,53,42),(79,39,57,50),(79,46,66,55)]:
    line((x,y,xt,yt),'#252035',3)
    line((x,y+2,xt,yt+2),'#96546b')
for x,y,h in [(8,58,12),(18,56,10),(30,58,6),(68,55,20),(58,57,12),(49,59,7)]:
    box((x-2,y,x+2,y+h),'#af5a62')
    for yy in range(y+1,y+h,3): line((x-1,yy,x+1,yy),'#ffba88')
for x,y,n in [(62,29,10),(16,36,6),(29,51,4),(50,55,3)]:
    line((x,y-n-5,x,y-n),'#b5787e')
    moon(x,y,n+2,'#a85365')
    moon(x,y,n,'#eb986e')
    box((x-n+2,y-n//2,x+n-2,y+n//2),'#ffd08a')
    line((x,y-n+2,x,y+n-2),'#f9ab77')
    line((x-n+2,y-n,x+n-2,y-n),'#412640',2)
    line((x-n+2,y+n,x+n-2,y+n),'#412640',2)
save('lantern')
