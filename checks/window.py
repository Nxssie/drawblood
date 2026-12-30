"""Uses the real window as a person would, with a virtual screen, sound card and mouse. Run by run.sh."""
import json,subprocess as S,time,threading,sys,os,wave,struct,math
D=sys.argv[1]
def sh(c): return S.run(c,shell=True,capture_output=True,text=True).stdout.strip()
class M:
    def __init__(s):
        s.p=S.Popen([D,'mcp'],stdin=S.PIPE,stdout=S.PIPE,text=True); s.n=0
        s.rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'t','version':'1'}})
        s.p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
    def rpc(s,m,p):
        s.n+=1; s.p.stdin.write(json.dumps({'jsonrpc':'2.0','id':s.n,'method':m,'params':p})+'\n'); s.p.stdin.flush(); return json.loads(s.p.stdout.readline())
    def call(s,t,**a):
        r=s.rpc('tools/call',{'name':t,'arguments':a})['result']; return r.get('isError',False),r['content'][0]['text']
m=M(); song=lambda: json.loads(m.call('get_song')[1])
bad=[]
def ok(what,c,more=''):
    if not c: bad.append(what)
    print(('PASS ' if c else 'FAIL ')+what,more,flush=True)
def rec(name,secs):
    return S.Popen(f'timeout -s INT {secs} pw-record -P stream.capture.sink=true --target test-sink --rate 48000 --channels 2 --format s16 /tmp/{name}.wav',shell=True)
def levels(name,step=4800):
    w=wave.open(f'/tmp/{name}.wav'); d=w.readframes(w.getnframes()); x=struct.unpack('<%dh'%(len(d)//2),d)
    return [max(map(abs,x[i:i+step*2]),default=0) for i in range(0,len(x)-step*2,step*2)]
wid=sh("xdotool search --name ai | tail -1") or sh("xdotool search --onlyvisible --name '' | tail -1")
sh(f'xdotool windowfocus {wid}'); time.sleep(.5)
key=lambda k: (sh(f'xdotool key {k}'),time.sleep(.6))
n0=len(song()['tracks']); print('window',wid,sh(f'xdotool getwindowgeometry {wid}').replace('\n',' '))
# keyboard
p0=song()['playing']; key('space'); p1=song()['playing']; ok('Space plays',not p0 and p1)
r=rec('play',4); r.wait(); l=levels('play'); ok('sound comes out',max(l,default=0)>500,f'peak {max(l,default=0)}, blocks {len(l)}')
gap=max((len(list(g)) for k,g in __import__('itertools').groupby(l,lambda v:v==0) if k),default=0); ok('no holes in it',gap<=1,f'longest silence {gap*100} ms')
key('space'); ok('Space stops',not song()['playing'])
# What is chosen is silent, so whatever is left after the echoes is another track.
m.call('set_track',track=1,volume_db=-100); key('shift+space'); r=rec('alone',8); r.wait(); l=levels('alone'); ok('Shift+Space plays only the chosen track',len(l)>15 and max(l[-8:])==0 and song()['playing'] and song()['selected_track']==1,f'levels {l}')
key('Next'); r=rec('next',3); r.wait(); l=levels('next'); ok('and goes along with the choice',max(l,default=0)>300,f'peak {max(l,default=0)}'); key('space'); ok('Space stops it',not song()['playing']); m.call('undo')
# Automation through the AI, heard in the sound: the pad's level at zero by beat 2 then back up.
m.call('set_track',track=3,volume_db=0)
err,txt=m.call('set_automation',target='track 3 level',points=[[0,1],[2,0],[4,1]]); ok('AI draws automation',not err,txt)
s2=song(); mine=[c for c in s2['automation'] if c['target']=='track 3 level']; ok('and it is in the song',len(mine)==1 and len(mine[0]['points'])==3)
n0c=len([c for c in s2['automation'] if c['target']!='track 3 level'])
m.call('undo'); s3=song(); ok('undo takes the curve away',len(s3['automation'])==n0c)
# the AI waits for the mouse
S.run('import -window root /out/a.png',shell=True)
sh('xdotool mousemove 700 650 mousedown 1'); sh('xdotool mousemove_relative 30 0'); time.sleep(.3)
res={}
def ask():
    t=time.time(); res['r']=m.call('add_track',name='FromAI'); res['t']=time.time()-t
t=threading.Thread(target=ask); t.start(); time.sleep(2); waited='r' not in res; sh('xdotool mouseup 1'); t.join(10)
ok('AI waits while the mouse is down',waited and res['t']>1.9,f"{res['t']:.2f} s, {res['r']}")
ok('track added',len(song()['tracks'])==n0+1)
key('ctrl+z'); ok('Ctrl+Z takes it back',len(song()['tracks'])==n0)
# save
m.call('set_song',tempo=133); key('ctrl+s'); time.sleep(1); ok('Ctrl+S saves','bpm 133' in open('/tmp/ai.vein').read())
# another song while it plays, with the real dialog
key('space'); r=rec('swap',12); time.sleep(2); key('ctrl+o'); time.sleep(2)
S.run('import -window root /out/b.png',shell=True)
d=sh("xdotool search --onlyvisible --class zenity | tail -1"); print('dialog',d)
sh(f'xdotool windowfocus {d}'); time.sleep(.3); sh("xdotool type --delay 1 /tmp/other.vein"); time.sleep(.7); sh('xdotool key Return'); time.sleep(1.5)
if sh("xdotool search --onlyvisible --class zenity"): sh('xdotool key Return'); time.sleep(1.5)
s=song(); ok('opened through the dialog while playing',s['tracks'][0]['name']=='Other',f"{s['tempo']} playing={s['playing']}")
S.run('import -window root /out/c.png',shell=True)
sh(f'xdotool windowfocus {wid}')
if not s['playing']: key('space')
r.wait(); l=levels('swap'); ok('sound after the change',max(l[-20:],default=0)>500,' '.join(str(v//100) for v in l))
sys.exit(1 if bad else 0)
