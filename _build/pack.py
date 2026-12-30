import subprocess,os,json,wave,glob
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
os.makedirs('pk',exist_ok=True)
idx={}
for grp,br in (('n','14k'),('b','22k')):
    fs=sorted(f for f in glob.glob('p/*.opus') if (f.endswith('_b.opus') or f.endswith('_full.opus'))==(grp=='b'))
    out=wave.open(f'pk/{grp}.wav','wb'); out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000); pos=0
    for f in fs:
        sh('ffmpeg','-y','-loglevel','error','-i',f,'-ar','24000','-ac','1','-c:a','pcm_s16le','pk/t.wav')
        w=wave.open('pk/t.wav'); n=w.getnframes(); out.writeframes(w.readframes(n)); w.close()
        idx[os.path.basename(f)[:-5]]=[grp,pos,n]; pos+=n
        out.writeframes(b'\0\0'*4800); pos+=4800
    out.close()
    sh('ffmpeg','-y','-loglevel','error','-i',f'pk/{grp}.wav','-c:a','libopus','-b:a',br,'-application','voip',f'pk/{grp}.opus')
json.dump(idx,open('pk/idx.json','w'))
sh('bash','-c','cd pk && tar cf ../pk.tar idx.json n.opus b.opus && cd .. && rm -rf ch && mkdir ch && split -b 15000 -d -a 3 pk.tar ch/c')
print(len(idx),os.path.getsize('pk.tar'),len(os.listdir('ch')),{g:os.path.getsize(f'pk/{g}.opus') for g in 'nb'})
