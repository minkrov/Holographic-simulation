"""Edit actual Orion browser takes into a scored 1080p documentary demo."""
from story import *
from PIL import Image, ImageColor, ImageDraw, ImageFont
from functools import lru_cache
import argparse, bisect, json, os, subprocess
import numpy as np

W,H,FPS=1920,1080,30
DATA=json.loads((R/'takes/takes.json').read_text())
with Image.open(R/'takes'/DATA['takes']['wide']['frames'][0]['file']) as ref:
    DPR=ref.width/DATA['size'][0]
    assert abs(DPR-ref.height/DATA['size'][1])<.001
TAKES=DATA['takes']
INK='#edf3f5'; MUTE='#a4b8c2'; CYAN='#8ee4de'; AMBER='#f2c186'; DIM='#516a76'
BLUE='#112029'; LINE='#314752'; DARK='#0a1116'
RSC=Image.Resampling.BICUBIC
MAIN=(126,92,1668,886)
STAGE=(576,137,1276,807)
DIALOG=(788,112,960,816)
CUES=subtitles()
FF=os.environ.get('FFMPEG','ffmpeg')

@lru_cache(maxsize=96)
def font(family,weight,n): return ImageFont.truetype(str(R/'fonts'/f'{family}-{weight}.ttf'),n)

def F(n,kind='sans',weight=600): return font(kind,weight,n)

def rule(d,x,y,length,color=LINE):d.line((x,y,x+length,y),fill=color,width=1)

def mark(d,x,y,r=17,color=CYAN):
    pts=[(x-r*.48,y-r),(x+r*.48,y-r),(x+r,y-r*.48),(x+r,y+r*.48),
        (x+r*.48,y+r),(x-r*.48,y+r),(x-r,y+r*.48),(x-r,y-r*.48),(x-r*.48,y-r)]
    d.line(pts,fill=color,width=2,joint='curve');d.ellipse((x-4,y-4,x+4,y+4),fill=color)

Y,X=np.ogrid[:H,:W]
def backdrop():
    rr=np.exp(-(((X-1300)/920)**2+((Y-420)/620)**2)).astype(np.float32)
    arr=np.empty((H,W,3),np.uint8)
    for i,(b,k) in enumerate(((9,8),(15,14),(20,17))):arr[:,:,i]=np.minimum(255,b+k*rr).astype(np.uint8)
    bg=Image.fromarray(arr,'RGB'); d=ImageDraw.Draw(bg)
    for x in range(71,W-70,66):
        for y in range(88,1006,66):d.point((x,y),fill='#21323c')
    for x in (70,W-72): d.line((x,76,x,1001),fill='#18272d')
    return bg
BG=backdrop()

@lru_cache(maxsize=32)
def image(rel):
    with Image.open(R/'takes'/rel) as src: return src.convert('RGB')

@lru_cache(maxsize=80)
def insert(rel,crop,tw,th):
    return image(rel).transform((tw,th), Image.Transform.EXTENT,tuple(v*DPR for v in crop),resample=RSC)


def coords(take, sub):
    if sub is None: return (0,0,*DATA['size'])
    if isinstance(sub,tuple):return sub
    x,y,w,h=take['regions'][sub];return (x,y,x+w,y+h)


def point_cursor(d,x,y,size=1.0):
    xy=lambda seq:[(round(x+a*size),round(y+b*size)) for a,b in seq]
    d.polygon(xy([(2,2),(2,30),(9,22),(15,34),(21,31),(15,20),(27,20)]),fill='#080f14')
    d.polygon(xy([(0,0),(0,27),(7,19),(13,31),(18,29),(13,18),(24,18)]),fill='#eef6f7',outline='#20353d',width=2)


def footage(bg,name,box,sub=None,q=0,edge=True,mouse=False):
    take=TAKES[name]; f=take['frames'][min(len(take['frames'])-1,max(0,round(q*(len(take['frames'])-1))))]
    r=coords(take,sub)
    a,b,w,h=box;sourcew=r[2]-r[0];sourceh=r[3]-r[1];ratio=min(w/sourcew,h/sourceh)
    sw,sh=round(sourcew*ratio),round(sourceh*ratio);x=round(a+(w-sw)/2);y=round(b+(h-sh)/2)
    fr=insert(f['file'],r,sw,sh)
    d=ImageDraw.Draw(bg)
    if edge:d.rectangle((x-8,y-7,x+sw+8,y+sh+10),fill='#070d12')
    bg.paste(fr,(x,y))
    if edge:
        d.rectangle((x-1,y-1,x+sw,y+sh),outline=LINE,width=1)
        for dx,dy,hx,vy in [(x,y,1,1),(x+sw-1,y,-1,1),(x,y+sh-1,1,-1),(x+sw-1,y+sh-1,-1,-1)]:
            d.line((dx,dy,dx+17*hx,dy),fill=DIM,width=2);d.line((dx,dy,dx,dy+17*vy),fill=DIM,width=2)
    if mouse and f['cursor']:
        cx,cy=f['cursor']
        if r[0]<cx<r[2] and r[1]<cy<r[3]:point_cursor(d,x+(cx-r[0])*ratio,y+(cy-r[1])*ratio,ratio*.81)
    return (x,y,sw,sh)


def meta(d,label,x,y,color=CYAN,size=19):d.text((x,y),label,font=F(size,'mono',500),fill=color,anchor='lt')


def wrap(d,text,f,w):
    arr=[]
    for para in text.split('\n'):
        line=''
        for word in para.split():
            both=(line+' '+word).strip()
            if d.textlength(both,font=f)<=w or not line:line=both
            else: arr.append(line);line=word
        arr.append(line)
    return arr


def para(d,text,x,y,w,size=26,fill=MUTE,weight=400,step=None):
    f=F(size,weight=weight);line_h=step or round(size*1.32)
    for row in wrap(d,text,f,w):d.text((x,y),row,font=f,fill=fill,anchor='lt'); y+=line_h
    return y


def heading(d,kicker,title,desc='',xy=(105,313),limit=459,size=70, accent=CYAN):
    x,y=xy
    rule(d,x,y-23,44,accent);meta(d,kicker,x,y,accent)
    yy=y+59
    for row in title.split('\n'):
        d.text((x,yy),row,font=F(size),fill=INK,anchor='lt');yy+=round(size*1.07)
    if desc:para(d,desc,x,yy+26,limit,size=28)
    return yy


def pill(d,text,x,y,accent=CYAN,size=18):
    f=F(size,'mono',500);wid=round(d.textlength(text,font=f))+33
    d.rounded_rectangle((x,y,x+wid,y+40),radius=3,fill='#172b31',outline='#2c5159')
    d.rectangle((x+12,y+15,x+20,y+23),fill=accent)
    d.text((x+28,y+20),text,font=f,fill=accent,anchor='lm')
    return wid


def screen_note(d,text,box,yadd=18,fg=MUTE):
    x,y,w,h=box;meta(d,text,x,y+h+yadd,fg,17)


def tpose(t,a,b): return max(0,min(1,(t-a)/(b-a)))

def ease(q):return .5-.5*np.cos(np.pi*q)


def soft_color(color,q,background=DARK):
    a,b=map(ImageColor.getrgb,(background,color))
    return tuple(round(x+(y-x)*q) for x,y in zip(a,b))


def reveal(d,text,x,y,t,start,size,color=INK):
    q=float(ease(tpose(t,start,start+.42)))
    if q>0:d.text((x,y+round(15*(1-q))),text,font=F(size),fill=soft_color(color,q),anchor='lt')


def cursor_pulse(bg,name,box,age,sub=None,accent=CYAN):
    if not 0<=age<=.46:return
    cursor=TAKES[name]['frames'][0]['cursor']
    if not cursor:return
    x,y,w,h=box;l,top,r,b=coords(TAKES[name],sub)
    cx,cy=cursor
    if not l<cx<r or not top<cy<b:return
    x+=w*(cx-l)/(r-l);y+=h*(cy-top)/(b-top)
    d=ImageDraw.Draw(bg);q=age/.46;radius=10+26*q
    d.ellipse((x-radius,y-radius,x+radius,y+radius),outline=soft_color(accent,1-q),width=2)


def frame_label(d,text,box,yoff=27,color=MUTE):
    x,y,_,_=box;meta(d,text,x,y-yoff,color,17)


def full(bg,take,q=0,mouse=False):return footage(bg,take,MAIN,q=q,mouse=mouse)


def instrument(bg,take,kicker,title,desc, *, q=0, sub='stage', mouse=False,label=None, size=70):
    x=footage(bg,take,STAGE,sub,q,mouse=mouse)
    d=ImageDraw.Draw(bg);heading(d,kicker,title,desc,size=size)
    if label:screen_note(d,label,x)
    return x


def dialog(bg,take,kicker,title,desc,pulse=-1):
    f=footage(bg,take,DIALOG,'dialog',mouse=True)
    cursor_pulse(bg,take,f,pulse,'dialog')
    d=ImageDraw.Draw(bg);heading(d,kicker,title,desc,xy=(112,332),limit=529)
    screen_note(d,'LIVE WORKBENCH  /  '+kicker,f)


def compare(bg,q,t):
    pane=footage(bg,'split-orbit',(568,119,1275,824),'stage',q=q)
    d=ImageDraw.Draw(bg);x=105;y=258
    rule(d,x,y-24,44,CYAN);meta(d,'M-014  /  HOLE SPACING',x,y)
    if t<41.58:
        d.text((x,y+72),'Two',font=F(80),fill=INK,anchor='lt')
        d.text((x,y+158),'revisions.',font=F(80),fill=INK,anchor='lt')
        meta(d,'SAME SCALE · LINKED CAMERA',x,y+271,MUTE,17)
    else:
        d.text((x,y+74),'A to B.',font=F(72),fill=INK,anchor='lt')
        meta(d,'THE SAME TWO HOLE CENTRES',x,y+187,MUTE,17)
        reveal(d,'+2.0',x,513,t,44.53,112,CYAN)
        reveal(d,'mm',x+259,568,t,44.62,51,CYAN)

    # A/B spans in the side graphic share a common scale. The actual SVG
    # datums and their measurements stay visible in the untouched app footage.
    for i,(rev,val,span,col,at) in enumerate([('r06  BASELINE','42.0',315,MUTE,43.04),('r07  CURRENT','44.0',330,CYAN,44.55)]):
        y0=697+i*102
        rule(d,x,y0-10,398);meta(d,rev,x,y0+12,col,20)
        q0=ease(tpose(t,at,at+.34))
        if q0>0:
            c=soft_color(col,q0)
            d.text((x+398,y0+9),val+' mm',font=F(28,'mono',500),fill=c,anchor='rt')
            a0=x+8;a1=a0+span
            d.line((a0,y0+60,a0+(a1-a0)*q0,y0+60),fill=c,width=2)
            d.ellipse((a0-5,y0+55,a0+5,y0+65),outline=c,width=2)
            if q0>.95:d.ellipse((a1-5,y0+55,a1+5,y0+65),outline=c,width=2)
    screen_note(d,'AUTHORED DATUMS  A  /  B',pane,14)


def review_crop(bg,name,label,t):
    stage=footage(bg,name,(91,122,1184,806),'stage')
    side=footage(bg,name,(1331,150,484,773),(1124,112,1428,621),mouse=(name=='approve'))
    d=ImageDraw.Draw(bg);frame_label(d,label,side,color=AMBER)
    screen_note(d,'OVERLAY  /  SHARED ORIGIN',stage)
    screen_note(d,'+1 SAVED VIEW  /  +1 ANNOTATION',side)
    if name=='approve':cursor_pulse(bg,name,side,t-58.57,(1124,112,1428,621),AMBER)


def restore_crop(bg,name,t):
    side=footage(bg,name,(103,247,364,230),'savedViews',mouse=name!='saved')
    pane=footage(bg,name,(495,134,1342,795),'stage')
    d=ImageDraw.Draw(bg)
    state={'saved':('REVIEW SAVED',CYAN),'other-view':('SWITCH TO OVERVIEW',AMBER),
           'after-reload':('PAGE RELOADED',AMBER),'reopened':('REVIEW REOPENED',CYAN)}
    label,color=state[name]
    frame_label(d,label,pane,color=color)
    if name=='reopened':
        footage(bg,name,(103,512,364,370),'measurement')
        screen_note(ImageDraw.Draw(bg),'r06  /  r07  RESTORED',pane)
    elif name=='saved':
        toast=TAKES[name]['regions']['savedToast']
        if toast:
            x,y,w,h=toast
            footage(bg,name,(103,521,364,82),(x-12,y-8,x+w+12,y+h+8))
        screen_note(ImageDraw.Draw(bg),'ORIGINAL FILES UNCHANGED',pane)
    elif name=='after-reload':
        para(d,'The saved view is still here.',side[0],545,345,28)
        cursor_pulse(bg,name,side,t-63.61,'savedViews',AMBER)
    else:
        para(d,'Leave the review view.',side[0],545,345,28)


def rails(bg,t):
    d=ImageDraw.Draw(bg)
    d.rectangle((0,0,W,74),fill='#0d161c');mark(d,85,37,13)
    d.text((116,38),'ORION / WORKBENCH',font=F(20,'mono',600),fill=INK,anchor='lm')
    d.text((1849,37),'PROJECT DEMO  /  RELIVE',font=F(17,'mono',500),fill=MUTE,anchor='rm')
    rule(d,70,74,W-140)
    d.rectangle((0,995,W,H),fill='#0c151b');rule(d,70,995,W-140)
    ix=max(0,bisect.bisect_right([q[0] for q in CHAPTERS],t)-1)
    d.text((70,1032),f'{CHAPTERS[ix][1]} / {CHAPTERS[ix][2]}',font=F(17,'mono',500),fill=MUTE,anchor='lm')
    d.text((1848,1032),f'{int(t)//60:02d}:{int(t)%60:02d}  /  01:20',font=F(16,'mono',400),fill=MUTE,anchor='rm')
    cap=next((s for a,b,s in CUES if a<=t<b),None)
    if cap:
        f=F(36);lines=wrap(d,cap,f,1170)
        for j,line in enumerate(lines):d.text((W//2,1032+(j-(len(lines)-1)*.5)*35),line,font=f,fill=INK,anchor='mm')
    start,end=70,1850;all_edges=[b[0] for b in CHAPTERS]+[LENGTH]
    for a,b in zip(all_edges,all_edges[1:]):
        xa=start+round((end-start)*a/LENGTH);xb=start+round((end-start)*b/LENGTH)-5
        d.rectangle((xa,1068,xb,1070),fill='#2a3e48')
        if t>a:d.rectangle((xa,1068,min(xb,start+round((end-start)*t/LENGTH)),1070),fill=CYAN)


@lru_cache(maxsize=2)
def rendered_export():
    with Image.open(R/'takes/mount-plate-viewport.png') as im:
        return im.convert('RGB').resize((1200,812),RSC)


def picture(t):
    im=BG.copy();d=ImageDraw.Draw(im)
    if t<4.85:
        q=.78*tpose(t,.09,4.50)
        box=footage(im,'hook-orbit',(645,138,1285,815),'stage',q=q,edge=False)
        d=ImageDraw.Draw(im)
        y=224+round((1-ease(tpose(t,0,.52)))*21)
        rule(d,99,y-23,64,CYAN);meta(d,'A DIFFERENCE YOU CAN PROVE',99,y,CYAN,19)
        reveal(d,'One hole',91,y+87,t,-.10,112)
        reveal(d,'moved.',91,y+215,t,.64,112,CYAN)
        rule(d,99,y+374,431)
        meta(d,'r06  /  r07',99,y+402,MUTE,24)
        para(d,'Two revisions of the same mount plate.',99,y+453,469,29)
        screen_note(d,'LIVE 3D  /  BENCH ENCLOSURE',box,14)
    elif t<8.63:
        box=footage(im,'hook-orbit',(688,112,1190,844),'stage',q=.78+.22*ease(tpose(t,4.85,8.54)))
        d=ImageDraw.Draw(im);mark(d,167,275,45)
        meta(d,'REVISION REVIEW',108,360,CYAN,21)
        d.text((98,407),'Orion',font=F(109),fill=INK,anchor='lt')
        d.text((99,529),'Workbench',font=F(91),fill=INK,anchor='lt')
        para(d,'3D inspection and revision review, from the keyboard.',106,667,475,29)
        screen_note(d,'FIG 01  /  BENCH ENCLOSURE ASSEMBLY',box)
    elif t<14.65:
        box=full(im,'workspace-orbit',q=tpose(t,8.63,14.44))
        d=ImageDraw.Draw(im)
        d.line((box[0]-12,box[1]+154,box[0]-12,box[1]+585),fill=LINE,width=1)
        if t<10.98:
            meta(d,'MODEL TREE',76,box[1]+175,MUTE,17)
            rule(d,184,box[1]+184,55)
        elif t<12.04:
            meta(d,'EVIDENCE',box[0]+box[2]+53,box[1]+189,CYAN,17)
            rule(d,box[0]+box[2]+8,box[1]+197,33,CYAN)
        else:
            meta(d,'CONSOLE',87,box[1]+box[3]-163,MUTE,17)
            rule(d,174,box[1]+box[3]-155,65)
    elif t<16.42:
        instrument(im,'empty','01  /  FIELD KIT','Start with\na file.','Drop your own GLB or STL directly into the viewport.',label='A NEW LOCAL PROJECT')
    elif t<17.47:
        r=instrument(im,'drag','01  /  FIELD KIT','Drop to\nimport.','The actual file is validated in a browser worker.',label='GLB  /  SENSOR BRACKET')
        d=ImageDraw.Draw(im);x=r[0]+round(95-35*ease(tpose(t,16.42,17.47)));y=r[1]+r[3]-137
        d.rounded_rectangle((x,y,x+387,y+70),radius=5,fill='#1a3039',outline=CYAN,width=1)
        meta(d,'GLB',x+19,y+26,AMBER);d.text((x+80,y+35),'sensor-bracket.glb',font=F(23,'mono',500),fill=INK,anchor='lm')
        point_cursor(d,x+361,y+52,.98)
    elif t<20.55:
        dialog(im,'import-dialog','IMPORT  /  GLB','Real file.\nReal mesh.','The bracket, fasteners, and sensor module are separate parts in the source.',t-20.30)
    elif t<23.35:
        dialog(im,'scale-dialog','IMPORT  /  SCALE','Check\nthe scale.','Verify the displayed extents against the source dimensions before measuring.',t-23.11)
    elif t<26.40:
        q=tpose(t,23.42,26.32)
        instrument(im,'import-orbit','IMPORT  /  READY','Sensor\nbracket.','Original file and project stay on this device.',q=q,label='90 × 39 × 56 mm   /   GLB METRES, Y-UP')
        pill(ImageDraw.Draw(im),'SCALE CONFIRMED',105,748)
    elif t<28.91:
        pane=footage(im,'part-select',(513,142,1321,766),'stage')
        tree=footage(im,'part-select',(101,215,366,433),(0,48,244,324),mouse=True)
        d=ImageDraw.Draw(im);frame_label(d,'SELECT THE MOUNT PLATE',tree,color=CYAN)
        cursor_pulse(im,'part-select',tree,t-27.36,(0,48,244,324))
        screen_note(d,'BENCH ENCLOSURE  /  MOUNT PLATE',pane)
    elif t<31.79:
        instrument(im,'pull-apart','02  /  MOUNT PLATE','Pull it\napart.','Separate the cover, plate, and base without moving their model points.',q=tpose(t,29.0,31.26),sub=(244,48,1112,676),mouse=True,label='EXPLODE  /  PRESENTATION ONLY')
    elif t<34.6:
        instrument(im,'section','02  /  SECTION PLANE','Look\ninside.','A movable clip plane reveals the internal assembly.',q=tpose(t,31.84,34.13),sub=(244,48,1112,676),mouse=True,label='SECTION X  /  SOURCE UNCHANGED')
    elif t<36.71:
        instrument(im,'sectioned','02  /  SOURCE INTACT','Same\ngeometry.','Changes to the view never rewrite the source model.',label='SECTION X  /  SOURCE UNCHANGED')
    elif t<37.52:
        full(im,'pin-baseline',mouse=True)
        d=ImageDraw.Draw(im);pill(d,'PIN r06',80,351)
    elif t<38.14:
        box=full(im,'baseline-menu',mouse=True)
        cursor_pulse(im,'baseline-menu',box,t-37.90)
    elif t<46.08:
        compare(im,tpose(t,38.16,41.98),t)
    elif t<46.47:
        box=full(im,'evidence-trigger',mouse=True)
        cursor_pulse(im,'evidence-trigger',box,t-46.14)
    elif t<50.3:
        dialog(im,'evidence-dialog','M-014  /  EVIDENCE','Show\nthe points.','A and B resolve to coordinates in each revision. The distance ignores explode offsets.')
    elif t<54.30:
        q=tpose(t,50.83,54.15)
        footage(im,'type',(566,129,1262,602),'stage',q=q)
        d=ImageDraw.Draw(im);heading(d,'03  /  LOCAL COMMAND','Ask\nOrion.','The command applies to the active part and pinned revisions.',xy=(106,256),size=74,limit=418)
        actual=footage(im,'type',(180,766,1457,114),(15,820,790,864),q=q)
        frame_label(ImageDraw.Draw(im),'COMMAND CONSOLE',actual,color=MUTE)
        d=ImageDraw.Draw(im)
        qk=ease(tpose(t,53.89,54.18))
        if qk: pill(d,'ENTER',1634,805,soft_color(CYAN,qk))
    elif t<57.74:
        review_crop(im,'staged','03  /  STAGED REVIEW',t)
    elif t<58.94:
        review_crop(im,'approve','03  /  APPROVE THE REVIEW',t)
    elif t<60.55:
        restore_crop(im,'saved',t)
    elif t<63.93:
        restore_crop(im,'other-view' if t<62.08 else 'after-reload',t)
    elif t<67.30:
        restore_crop(im,'reopened',t)
    elif t<69.55:
        dialog(im,'export-dialog','04  /  HANDOFF','Take it\nwith you.','Download an annotated viewport PNG or a revision-aware JSON record.',t-69.31)
    elif t<72.1:
        im.paste(rendered_export(),(614,115));d=ImageDraw.Draw(im)
        d.rectangle((613,114,1814,927),outline=LINE,width=2)
        heading(d,'04  /  EXPORTED FILE','Keep the\nproof.','This is the actual PNG exported from the viewport.')
        meta(d,'mount-plate-viewport.png',615,951,CYAN,17)
    else:
        q=tpose(t,72.10,76.30)
        footage(im,'end-orbit',(698,115,1162,812),'stage',q=q,edge=False)
        d=ImageDraw.Draw(im)
        mark(d,130,233,32)
        meta(d,'A 3D REVIEW WORKBENCH',105,312,CYAN)
        if t<75.60:
            for i,(s,color) in enumerate([('Inspect.',INK),('Prove.',INK),('Keep the evidence.',CYAN)]):
                # Land each line at the start of the corresponding voice phrase.
                reveal(d,s,98,376+i*112,t,(72.16,73.57,74.55)[i],84 if i<2 else 62,color)
        else:
            d.text((100,380),'Orion',font=F(109),fill=INK,anchor='lt')
            d.text((99,505),'Workbench',font=F(90),fill=INK,anchor='lt')
            rule(d,105,667,514,CYAN);meta(d,'OPEN THE LIVE APP',105,705,CYAN,20)
            meta(d,'https://minkrov.github.io/',105,750,INK,20)
            meta(d,'Holographic-simulation/',105,782,INK,20)
        meta(d,'Real app footage  ·  AI-assisted implementation and narration',104,919,MUTE,17)
    return im


# Very short dissolves at narrative boundaries; input actions use hard cuts.
DISSOLVES={4.85:.17,8.63:.19,14.65:.18,26.40:.14,50.30:.15,60.55:.16,72.10:.19}


def shot(t):
    im=picture(t)
    for at,duration in DISSOLVES.items():
        if at<=t<at+duration:
            im=Image.blend(picture(at-1/FPS),im,ease(tpose(t,at,at+duration)))
            break
    rails(im,t)
    return im


def poster():
    bg=BG.copy();box=footage(bg,'hook-orbit',(650,104,1242,856),'stage',q=.27,edge=True)
    d=ImageDraw.Draw(bg);mark(d,135,218,30)
    meta(d,'PROJECT DEMO   /   RELIVE',102,291,CYAN,23)
    d.text((93,353),'Orion',font=F(130),fill=INK,anchor='lt')
    d.text((93,500),'Workbench',font=F(98),fill=INK,anchor='lt')
    rule(d,102,670,525);meta(d,'M-014   /   +2.0 mm',102,708,AMBER,25)
    para(d,'A 3D revision review, from file to evidence.',101,777,513,30)
    rule(d,70,1001,1780)
    meta(d,'CAPTURED FROM THE RUNNING WEB APP',70,1027,MUTE,17)
    d.text((1850,1038),'01:20  /  1080P',font=F(18,'mono',500),fill=MUTE,anchor='rm')
    bg.save(OUT/'orion-workbench-poster.jpg',quality=94,optimize=True,subsampling=0)


def render(preview=False):
    if preview:
        stills=[1.1,6.2,11.6,16.84,18.8,21.4,24.1,27.6,30.2,33.1,35.5,37.83,39.7,44.99,47.73,53.4,55.7,59.43,62.68,65.2,68.2,70.45,74.7,77.5]
        cols=3;rows=(len(stills)+cols-1)//cols
        sheet=Image.new('RGB',(1536,rows*311),'#0b1216');d=ImageDraw.Draw(sheet)
        for i,t in enumerate(stills):
            im=shot(t); im.save(R/f'frame-{t:05.2f}.jpg',quality=93)
            x=i%cols*512;y=i//cols*311
            sheet.paste(im.resize((512,288),Image.Resampling.LANCZOS),(x,y))
            d.text((x+10,y+299),f'{t:05.2f}',font=F(14,'mono',500),fill=INK,anchor='lm')
        sheet.save(R/'edit-review.jpg',quality=90,optimize=True)
        return
    # H.264/AAC, browser-friendly chroma format, moov atom at the front for seeking.
    out=OUT/'orion-workbench-demo.mp4'
    ff=[FF,'-y','-hide_banner','-loglevel','warning','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-i',str(R/'mix.wav'),'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','fast','-crf','18','-profile:v','high','-level:v','4.1','-maxrate','10M','-bufsize','20M','-threads','2','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-metadata','title=Orion Workbench — One hole moved','-metadata','comment=Relive project demo. Real browser capture; AI-assisted implementation and narration.','-shortest',str(out)]
    with subprocess.Popen(ff,stdin=subprocess.PIPE) as proc:
        try:
            for i in range(round(LENGTH*FPS)):
                proc.stdin.write(shot(i/FPS).tobytes())
                if i%300==0:print(f'Encoded picture {i/FPS:.1f}s / {LENGTH:.1f}s',flush=True)
        finally:proc.stdin.close()
        if proc.wait():raise SystemExit('encoding failed')
    print(out,out.stat().st_size,'bytes',flush=True)
    export_captions()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true');a=p.parse_args()
    poster();render(a.preview)
