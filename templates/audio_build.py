"""Build the film soundtrack: placed voiceover + synthesized SFX (all original, no samples). Output audio/mix.wav (48k stereo, 31.4s)."""
import numpy as np, scipy.io.wavfile as w, scipy.signal as sg, json
SR=48000; OUT0=27.0; OUTD=5.2; TAIL=2.6; DUR=OUT0+OUTD; LOGO=DUR-TAIL+.15; N=int(SR*DUR)
rng=np.random.default_rng(7)
sr,vo=w.read('audio/vo.wav'); vo=vo.astype(float)/32768
# (cut_start, cut_end, speech_onset, film_time_for_onset, text)
sr2,vo2=w.read('audio/vo2.wav'); vo2=vo2.astype(float)/32768
SEG=[(0.00,2.03,0.06,0.30,"Your agent gets its own computer.",vo),
     (2.03,4.10,2.25,2.40,"Close your laptop and head out.",vo),
     (4.10,5.22,4.31,7.30,"Open your phone.",vo),
     (5.22,6.85,5.39,12.35,"It's right where you left it.",vo),
     (6.85,8.55,7.02,15.45,"It runs for you alone.",vo),
     (0.00,1.80,0.02,18.25,"Your funds don't need it running.",vo2),
     (1.80,3.78,2.00,21.40,"Close a position anytime.",vo2),
     (3.78,6.15,3.98,24.95,"Near the markets, around the clock.",vo2)]
V=np.zeros(N); table=[]
for a,b,on,ft,txt,src in SEG:
    x=src[int(a*SR):int(b*SR)].copy(); f=int(.012*SR); x[:f]*=np.linspace(0,1,f); x[-f:]*=np.linspace(1,0,f)
    st=int((ft-(on-a))*SR); V[st:st+len(x)]+=x[:max(0,min(len(x),N-st))]
    # speech end inside the segment (last sample above threshold)
    env=np.abs(x); idx=np.where(env>0.02)[0]; end=ft-(on-a)+(idx[-1]/SR if len(idx) else len(x)/SR)
    table.append([round(ft,2),round(end,2),txt])
json.dump(table,open('audio/vo_table.json','w'))
L=np.zeros(N); R=np.zeros(N)
def put(sig,t,g=1.0,pan=0.0):
    if t<6.0 or t>23.4: return    # opening cues come from the clip; nothing after the K10 cut (old K11/end card removed)
    t+=3.5
    i=int(t*SR); n=min(len(sig),N-i)
    if n<=0: return
    L[i:i+n]+=sig[:n]*g*np.sqrt((1-pan)/2); R[i:i+n]+=sig[:n]*g*np.sqrt((1+pan)/2)
def env(n,a,d):  # attack / exp decay
    t=np.arange(n)/SR; e=np.exp(-t/d); k=int(a*SR)
    if k>0: e[:k]*=np.linspace(0,1,k)
    return e
def bp(x,lo,hi,o=2): b,a=sg.butter(o,[lo/(SR/2),hi/(SR/2)],'band'); return sg.lfilter(b,a,x)
def lp(x,f,o=2): b,a=sg.butter(o,f/(SR/2)); return sg.lfilter(b,a,x)
def tone(f,d,a=.004,dec=.15,h=()):
    n=int(d*SR); t=np.arange(n)/SR; s=np.sin(2*np.pi*f*t)
    for m,g in h: s+=g*np.sin(2*np.pi*f*m*t)
    return s*env(n,a,dec)
def tick(f=2600,d=.03): n=int(d*SR); return bp(rng.standard_normal(n),f*.7,f*1.3)*env(n,.0005,.006)*3+tone(f*.5,d,.0005,.008)*.4
def thud():
    n=int(.5*SR); t=np.arange(n)/SR; f=90*np.exp(-t*6)+45; ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*env(n,.002,.12)+lp(rng.standard_normal(n),900)*env(n,.0005,.015)*.6
def whoosh(d=.62,peak=.55,lo=300,hi=4200):
    n=int(d*SR); t=np.arange(n)/SR; x=rng.standard_normal(n); out=np.zeros(n); blk=480
    for i in range(0,n,blk):  # moving band = doppler-ish sweep
        p=i/n; fc=lo*(hi/lo)**(np.sin(np.pi*p))
        out[i:i+blk]=bp(x[max(0,i-2000):i+blk],fc*.6,min(fc*1.6,SR/2-100))[-len(out[i:i+blk]):]
    shape=np.where(t<d*peak,(t/(d*peak))**2,np.exp(-(t-d*peak)/(d*.18)))
    return out*shape
def chime(fs,d=.9,dec=.35,gap=.07):
    out=np.zeros(int((d+gap*len(fs))*SR))
    for k,f in enumerate(fs): s=tone(f,d,.003,dec,((2,.18),(3,.06))); i=int(k*gap*SR); out[i:i+len(s)]+=s
    return out
def pop(f=900): n=int(.12*SR); t=np.arange(n)/SR; fr=f*(1+1.2*np.exp(-t*60)); return np.sin(2*np.pi*np.cumsum(fr)/SR)*env(n,.001,.03)
def blip(f): return tone(f,.18,.002,.05,((2,.15),))
# ---------- cues (film time) ----------
put(thud(),1.0,.28)                                   # laptop lid shuts (AIGC K1)
put(tick(3200,.03),5.8,.25)                           # phone screen wakes
for t0,pan in [(6.32,0),(11.22,.2),(14.22,-.3),(21.22,.2)]: put(whoosh(.62),t0,.22,pan)   # match cut + whip pans
put(whoosh(.7,.6,250,2500),23.2,.12)            # in/out of AIGC ending
put(tick(2400,.04),6.9,.35)                           # tap Minara icon
for t0 in (7.0,7.45,7.9): put(tone(520,.25,.01,.08),t0,.10,-.4)   # amber wake signal rising
put(chime([660,990],.9,.3,.06),8.4,.09,-.3)            # cloud machine wakes (green)
for i,t0 in enumerate((8.30,8.42,8.54)): put(blip(880+i*220),t0,.12,-.2+i*.2)   # chat drops into phone
for i,t0 in enumerate((9.25,9.40,9.55)): put(pop(1200+i*150),t0,.16,.5)        # synced checks
put(tick(1800,.05),12.6,.35); put(tone(140,.12,.001,.03),12.6,.25)             # lock shackle
for i,t0 in enumerate((12.55,12.8,13.05)): put(pop(1000+i*120),t0,.15,.5)       # tags
put(tone(2600,.6,.001,.2,((1.5,.4),(2.7,.2))),13.82,.10,.3)                    # key clinks into vault
for t0 in (13.9,14.0,14.1): put(tick(1500,.03),t0,.2,.3)                         # dial turns
put(tick(2400,.04),16.5,.35)                          # click Market
put(whoosh(.35,.5,600,3000),16.95,.08)                 # dialog rises
for k in range(6): put(tick(3400,.02),17.4+k*.16,.14)  # slider detents
put(tick(2400,.04),18.9,.35)                          # click Confirm close
put(whoosh(.55,.75,500,5000),18.92,.13,.5)             # order route zips to exchange
put(chime([784,1175],.8,.3,.07),19.45,.10,.5)          # order accepted at exchange
put(pop(700),19.72,.12)                               # toast
put(tone(330,.3,.005,.1),19.86,.12,-.6)                # agent: still off
for i in range(4): put(pop(800+i*90),21.65+i*.08,.10,(-.5,.5)[i%2])  # exchange nodes
for k in range(14): put(tick(4200,.015),21.95+k*.09,.07+.03*(k%2))     # clock fast-forward
put(chime([523,784,1046],1.6,.6,.05),26.0,.09)         # avatar lands (K11)
for i,t0 in enumerate((26.65,26.75,26.85)): put(pop(1100+i*140),t0,.08,(-.4,0,.4)[i])  # end chips
put(chime([392,587],1.4,.5,.06),28.05,.07)             # end card
import subprocess
subprocess.run(['ffmpeg','-v','error','-y','-i','opening.mp4','-vn','-ac','2','-ar',str(SR),'audio/op.wav'],check=True)
_,op=w.read('audio/op.wav'); op=op.astype(float)/32768; f=int(.25*SR); op[-f:]*=np.linspace(1,0,f)[:,None]
L[:len(op)]+=op[:,0]*.75; R[:len(op)]+=op[:,1]*.75
subprocess.run(['ffmpeg','-v','error','-y','-i','outro.mp4','-vn','-ac','2','-ar',str(SR),'audio/ou.wav'],check=True)
_,ou=w.read('audio/ou.wav'); ou=ou.astype(float)/32768; f=int(.2*SR); ou[:f]*=np.linspace(0,1,f)[:,None]; ou[-int(.6*SR):]*=np.linspace(1,0,int(.6*SR))[:,None]
i0=int(OUT0*SR); n=min(len(ou),N-i0); L[i0:i0+n]+=ou[:n,0]*.75; R[i0:i0+n]+=ou[:n,1]*.75
_c=chime([523,784,1046],1.6,.6,.05)*.09; i1=int(LOGO*SR); n=min(len(_c),N-i1); L[i1:i1+n]+=_c[:n]*.7; R[i1:i1+n]+=_c[:n]*.7   # logo reveal
S=np.stack([L,R],1)
# VO ducking not needed (no music); just level: VO peak ~ -1dB, SFX bus under it
S*=1.0
mix=S+np.stack([V,V],1)*1.05
pk=np.max(np.abs(mix)); mix*= (0.89/pk if pk>0.89 else 1)
w.write('audio/mix.wav',SR,(mix*32767).astype(np.int16))
w.write('audio/sfx.wav',SR,(S/ max(1e-9,np.max(np.abs(S)))*0.7*32767).astype(np.int16))
w.write('audio/vo_placed.wav',SR,(np.stack([V,V],1)*32767).astype(np.int16))
print(json.dumps(table))

# slices for the merge skill (intro / body / outro audio overrides)
for name,a,b in [('intro',0,10.0),('body',10.0,OUT0),('outro',OUT0,DUR)]:
    seg=mix[int(a*SR):int(b*SR)]; w.write(f'audio/{name}_audio.wav',SR,(seg*32767).astype(np.int16))
