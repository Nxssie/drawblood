"""Measures what is heard: how loud the drive is, how far the duck goes and when the swing comes."""
import numpy as np,subprocess,re,wave,sys
import tempfile,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
B=str(ROOT/'build/drawblood')
T=tempfile.mkdtemp()
src=open(ROOT/'demo/demo.vein').read()
head,*tr=re.split(r'(?m)^(?=track )',src)
def song(keep,mod={},h=head,name='x'):
    out=h
    for t in tr:
        n=t.split('\n')[0][6:]
        t=re.sub(r'(?m)^(reverb|delay|drive|duck) .*\n','',t)
        for k,v in mod.get(n,{}).items(): t=t.replace('\n',f'\n{k} {v}\n',1)
        if n not in keep: t=t.replace('\n','\nmute\n',1)
        out+=t
    p=f'{T}/{name}.vein'; open(p,'w').write(out)
    w=p[:-5]+'.wav'; r=subprocess.run([B,'export',p,w],capture_output=True,text=True)
    assert r.returncode==0,r.stderr
    f=wave.open(w); d=np.frombuffer(f.readframes(f.getnframes()),np.uint8).reshape(-1,3)
    x=(d[:,0].astype(np.int32)<<8|d[:,1].astype(np.int32)<<16|d[:,2].astype(np.int32)<<24)>>8
    return x.reshape(-1,f.getnchannels()).astype(float)/8388608,w
def lufs(w):
    e=subprocess.run(['ffmpeg','-hide_banner','-i',w,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    e=e[e.rindex('Summary'):]; return float(re.search(r'I:\s+(-?[\d.]+)',e)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',e)[1])
print('DRIVE: LUFS/peak by knob')
for n in ['Drums','Bass','Chords','Pad','Lead']:
    row=[]
    for v in [0,50,125,250,500,750,1000]:
        _,w=song([n],{n:{'drive':v}} if v else {},name='dr'); row.append('%.1f/%.1f'%lufs(w))
    print(f'{n:7}',*row)
print('DUCK 1000/700/500: gain around the kicks')
fr=48000*60/122
kicks=sorted({int(l.split()[1]) for l in tr[0].split('\n') if l.startswith('note') and l.split()[3]=='36'})
for n,v in [('Pad',700),('Bass',500),('Pad',1000)]:
    a,_=song([n],{},name='a'); b,_=song([n],{n:{'duck':v}},name='b')
    m=min(len(a),len(b)); a,b=a[:m,0],b[:m,0]
    # RMS in blocks of 1 ms: the ratio is the gain the duck applied, away from zeros.
    BLK=48
    lows=[];back=[];step=[]
    for k in kicks:
        s0=int(k/960*fr)
        if s0+15000>m: continue
        xa=a[s0:s0+int(fr*.9)]; xb=b[s0:s0+int(fr*.9)]
        nb=len(xa)//BLK
        ra=np.sqrt((xa[:nb*BLK].reshape(nb,BLK)**2).mean(axis=1)); rb=np.sqrt((xb[:nb*BLK].reshape(nb,BLK)**2).mean(axis=1))
        good=ra>0.002
        if good.sum()<20: continue
        g=np.where(good, rb/np.where(good,ra,1), np.nan)
        lows.append(np.nanmin(g))
        q=np.where(g[12:]>0.99)[0]; back.append((q[0]+12) if len(q) else np.nan)
        step.append(np.nanmax(np.abs(np.diff(g))))
    print(n,v,'kicks',len(lows),'deepest',np.round(min(lows),3),'back ms',np.round(np.nanmedian(back),0),'max change per ms',np.round(max(step),3),'')
print('SWING: a hat on every sixteenth')
import re as _r
h2='vein 4\nbpm 120\nloop 7680\nmaster 700\n'
tr[:]=['track Drums\nlevel 800\nplugin builtin:drums\n'+''.join(f'note {i*240} 60 42 100\n' for i in range(32))]
def on(x):
    e=np.abs(x[:,0]); out=[]; last=-9999
    for i in range(32):
        a=int(i*6000); w=e[a:a+5900]; q=np.where(w>.02)[0]; out.append((a+q[0]) if len(q) else -1)
    return np.array(out)
ref=on(song(['Drums'],{},h=h2,name='a')[0])
for p in [54,58,62,67]:
    x=song(['Drums'],{},h=h2+f'swing {p} 16\n',name='b')[0]
    e=np.abs(x[:,0]); want=(p-50)/100*12000
    got=[]
    for i in range(1,32,2):
        a=ref[i]-20; w=e[a:a+5900]; base=e[a-300:a].max(); q=np.where(w>max(base*3,.02))[0]; got.append((a+q[0]-ref[i])/48 if len(q) else np.nan)
    print(p,'expected ms',round(want/48,1),'got',np.round(np.nanmin(got),1),np.round(np.nanmax(got),1))
