"""Original synth score + selected voice. No third-party recordings or loops."""
from story import *
from math import pi
import numpy as np
import subprocess
import os
import wave

ff=os.environ.get('FFMPEG','ffmpeg')
S=48000
rng=np.random.default_rng(49234)
voice=np.zeros(int(S*LENGTH),np.float32)
score=np.zeros((len(voice),2),np.float32)
sfx=np.zeros_like(score)
duck=np.ones(len(voice),np.float32)

def load_voice(file,rate):
    args=[ff,'-v','error','-i',file,'-ac','1','-ar',str(S),'-af', f'atempo={rate},highpass=f=78,lowpass=f=11000,acompressor=threshold=0.11:ratio=2.2:attack=7:release=78','-f','f32le','-']
    a=np.frombuffer(subprocess.check_output(args),np.float32).copy()
    segments=a[:len(a)//1200*1200].reshape(-1,1200)
    rms=np.sqrt((segments*segments).mean(axis=1))
    ref=np.median(rms[rms>0.007]);a*=min(5,.133/max(.003,ref))
    a[:220]*=np.linspace(0,1,220);a[-1400:]*=np.linspace(1,0,1400)
    return a

for t,rate,name,_ in VO:
    sample=load_voice(R/'voice'/f'{name}.wav',rate)
    i=round(t*S);m=min(len(sample),len(voice)-i);sample=sample[:m]
    voice[i:i+m]+=sample
    print(f'{t:.2f} {name}: {m/S:.3f}s rms {np.sqrt(np.mean(sample**2)):.3f}',flush=True)
    # Duck the bed gradually across the whole thought, not syllable-by-syllable.
    a=max(0,i-int(.16*S));b=min(len(voice),i+m+int(.25*S))
    env=np.ones(b-a,np.float32)*.53
    if i>a: env[:i-a]=np.linspace(1,.53,i-a)
    if b>i+m: env[i+m-a:]=np.linspace(.53,1,b-i-m)
    duck[a:b]=np.minimum(duck[a:b],env)


def time(length):return np.arange(int(S*length),dtype=np.float32)/S

def put(bus,clip,at,gain,pan=0):
    ix=round(at*S);a=max(0,-ix);b=min(clip.shape[0],len(bus)-ix)
    if b<=a: return
    m=clip[a:b,None]*gain
    gains=np.sqrt([1-pan,1+pan])
    bus[ix+a:ix+b]+=m*gains


def note(midi):return 440*2**((midi-69)/12)

def ads(t,attack,release):return np.minimum(1,t/attack)*np.minimum(1,(t[-1]-t)/release)


def pulse(at,midi,sec,gain):
    t=time(sec);w=2*pi*note(midi)*t
    tone=np.sin(w)+.23*np.sin(2*w-.4)+.08*np.sin(3*w+.6)
    put(score,tone*np.exp(-t*4.7)*ads(t,.019,.11),at,gain)


def pad(at,chord,sec,gain):
    q=time(sec);env=ads(q,.62, .70)
    for j,num in enumerate(chord):
        w=2*pi*note(num)*q
        tone=(np.sin(w+.38*np.sin(q*1.67+(j+1)*.7))+.22*np.sin(2*w+.32*np.sin(q*2.61)))*env
        put(score,tone,at+(j%3)*.026,gain,(-.58,-.24,.28,.58)[j%4]);
        put(score,np.sin(w*1.0018)*env,at+.07,gain*.37,(.44,.15,-.20,-.48)[j%4]);


def bell(bus,at,midi,sec,gain,pan):
    q=time(sec);w=2*pi*note(midi)*q
    metal=np.sin(w+.33*np.exp(-q*7.1)*np.sin(2.008*w))+.15*np.sin(3.01*w)*np.exp(-q*9)
    put(bus,metal*np.exp(-q*5.1)*ads(q,.012,.10),at,gain,pan)
    if sec>.36:
        put(bus,metal*np.exp(-q*7.3)*ads(q,.022,.14),at+.28,gain*.24,-pan)


def kick(at,gain):
    q=time(.28);phase=2*pi*(44*q+43*.044*(1-np.exp(-q/.044)))
    put(score,np.sin(phase)*np.exp(-q*19)*ads(q,.004,.07),at,gain)


def tick(bus,at,dur,gain,pan,sharp=1):
    q=time(dur);n=rng.normal(0,1,len(q)).astype(np.float32)
    n=np.diff(n,prepend=0)*.62;env=np.exp(-q/(dur*.27))*ads(q,.003,.013)
    put(bus,(n+sharp*.24*np.sin(2*pi*(1480*q-5800*q*q)))*env,at,gain,pan)


def air(at,sec,gain):
    q=time(sec);n=rng.normal(0,1,len(q)).astype(np.float32)
    low=np.convolve(n,np.ones(48)/48,mode='same');en=np.sin(np.pi*q/sec)**2
    put(sfx, (low*.8+np.sin(2*pi*(74*q+95*q*q))*.11)*en, at,gain,-.32)
    put(sfx, (low*.7+np.sin(2*pi*(79*q+91*q*q))*.11)*en, at+.038,gain,.38)

chords=[(38,[50,57,60,64],[62,69,72,76,74,69,65,64]),(34,[46,53,57,60],[62,65,69,72,74,69,65,60]),(41,[48,53,57,62],[65,69,72,77,76,72,69,64]),(36,[48,55,60,62],[67,72,74,79,76,74,67,62])]
beat=.50
for bar in range(int(LENGTH/(4*beat))+1):
    at=bar*4*beat
    root, chord, arp=chords[(bar//2)%len(chords)]
    if at>=LENGTH-1.6: continue
    pad(at,chord,2.57,.034 if 40<at<48 else .026)
    if at<73:
        pulse(at,root,.78,.101)
        pulse(at+1.25,root+(12 if bar%3==1 else 0),.58,.070)
    if at<=72:
        for k in range(8):
            if 45<at<50 and k in (1,3,5):continue
            bell(score,at+k*beat/2,arp[(k+bar%2*2)%8],.54,.041 if k in (0,4) else (.029 if k%2==0 else .021),.58*(-1)**k)
    if 4.8<=at<72.5:
        kick(at,.142);kick(at+beat*2,.111)
        if bar%4==3:kick(at+beat*3.5,.061)
        for i in [1,3]:tick(score,at+beat*i,.17,.037,.20*(-1)**i,.48)
        for i in range(8):tick(score,at+beat*(i/2+.115),.054,.018 if i%2==0 else .029,.33*(-1)**i)
    if at<3:
        kick(at,.14);kick(at+1.5,.081)

# Cues follow the real interactions, with distinct pitch for compare and approval.
for t in [4.78,14.52,26.31,37.42,50.25,60.49,72.0]:air(t-.20,.47,.075)
for t in [16.47,17.48,20.57,23.34,27.38,28.91,31.81,37.53,38.00,46.08,54.31,58.92,62.08,63.93,67.31,69.55]:
    tick(sfx,t,.075,.061,.16);bell(sfx,t+.014,73,.32,.036,-.12)
# Short tactile sound synchronized to the actual typed phrase.
for i in range(51):
    if i not in {8,16,23,29,34,43}:tick(sfx,50.83+i*.065,.037,.015+(.012 if i%5==0 else 0),(-1)**i*.24,.55)
for index,t in enumerate([41.60,43.16,44.66,44.93,58.95,59.09,59.24,75.63,75.86,76.04]):
    bell(sfx,t,[62,69,74,81,62,69,76,57,62,69][index],.93,.073,.33*(-1)**index)

fade=np.ones(len(voice),np.float32)
fade[:int(.08*S)]=np.linspace(0,1,int(.08*S))
fade[-int(.88*S):]=np.linspace(1,0,int(.88*S))
mix=(score*duck[:,None]+sfx*.92+voice[:,None])*fade[:,None]
# Mild symmetric limiting; leave headroom for the AAC encoder.
mix=np.tanh(mix*1.10)*.88
with wave.open(str(R/'mix.wav'),'wb') as wav:
    wav.setparams((2,2,S,0,'NONE','not compressed'))
    wav.writeframes((mix*32767).astype('<i2').tobytes())
export_captions()
