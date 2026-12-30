import json,subprocess,asyncio,re,sys,os
sys.path.insert(0,'/home/user/pylib')
import edge_tts
D=json.load(open('d.json'))
V={'nar':'en-US-ChristopherNeural',('M','US'):'en-US-GuyNeural',('W','US'):'en-US-JennyNeural',('M','UK'):'en-GB-RyanNeural',('W','UK'):'en-GB-SoniaNeural'}
os.makedirs('w',exist_ok=True); os.makedirs('out',exist_ok=True)
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
def fix(t): return re.sub(r'\bMs\.?(?=\s)','Miz',t)
cnt=[0]
async def tts(text,voice):
    cnt[0]+=1; p=f'w/t{cnt[0]:04d}'
    for k in range(4):
        try:
            await edge_tts.Communicate(fix(text),voice).save(p+'.mp3'); break
        except Exception as e:
            print('retry',e); await asyncio.sleep(2)
    sh('ffmpeg','-y','-loglevel','error','-i',p+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ar','24000','-ac','1',p+'.wav')
    return p+'.wav'
def sil(d):
    p=f'w/s{int(d*1000)}.wav'
    if not os.path.exists(p): sh('ffmpeg','-y','-loglevel','error','-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t',str(d),p)
    return p
def body_from(f):
    sh('ffmpeg','-y','-loglevel','error','-i',f,'-ar','24000','-ac','1','w/o.wav')
    r=sh('ffmpeg','-hide_banner','-i','w/o.wav','-af','silencedetect=noise=-35dB:d=0.8','-f','null','-').stderr
    S=[(float(a)-float(b),float(a),float(b)) for a,b in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)',r)]  # start,end,dur
    first=[s for s in S if s[1]<12][0]
    long=[s for s in S if s[2]>5][0]
    pre=[s for s in S if s[1]<long[0]-0.5 and s[1]>first[1]+5][-1]
    b0,b1=first[1]-0.05,pre[0]+0.15
    p=f'w/b_{os.path.basename(f)}.wav'
    sh('ffmpeg','-y','-loglevel','error','-i','w/o.wav','-ss',f'{b0:.3f}','-to',f'{b1:.3f}',p)
    return p,round(b0,2),round(b1,2)
async def main():
    log=[]
    for d in D:
        n=d['n']; parts=[await tts(d['intro'],V['nar']),sil(1.0)]
        if d['re']:
            for i,(sp,ac,tx) in enumerate(d['lines']):
                parts.append(await tts(tx,V[(sp[0],ac)]))
                parts.append(sil(0.45))
            parts[-1]=sil(1.3); info='re-record'
        else:
            b,b0,b1=body_from(d['f']); parts+= [b,sil(1.3)]; info=f'body {b0}-{b1}'
        for k,q in enumerate(d['qs']):
            parts.append(await tts(f'Number {n+k}. {q}',V['nar'])); parts.append(sil(6.0))
        open('w/c.txt','w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
        o=f'out/s1_{n:03d}.mp3'
        r=sh('ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','w/c.txt','-af','loudnorm=I=-18:TP=-1.5:LRA=11','-ar','24000','-ac','1','-b:a','40k',o)
        dur=sh('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',o).stdout.strip()
        print(n,d['f'],info,dur,r.stderr[:100],flush=True)
    # Part 2 no.12 (Ms.)
asyncio.run(main()); print('DONE')
