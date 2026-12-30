import json,subprocess,asyncio,re,sys,os
sys.path.insert(0,'/home/user/pylib')
import edge_tts
J=json.load(open('d2.json'))
V={'nar':'en-US-ChristopherNeural',('M','US'):'en-US-GuyNeural',('W','US'):'en-US-JennyNeural',('M','UK'):'en-GB-RyanNeural',('W','UK'):'en-GB-SoniaNeural'}
os.makedirs('w2',exist_ok=True); os.makedirs('p',exist_ok=True)
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
def fix(t): return re.sub(r'\bMs\.?(?=\s)','Miz',t)
cnt=[0]
async def tts(text,voice):
    cnt[0]+=1; p=f'w2/t{cnt[0]:04d}'
    for k in range(5):
        try:
            await edge_tts.Communicate(fix(text),voice).save(p+'.mp3'); break
        except Exception as e:
            print('retry',e,flush=True); await asyncio.sleep(2)
    sh('ffmpeg','-y','-loglevel','error','-i',p+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ar','24000','-ac','1',p+'.wav')
    return p+'.wav'
def sil(d):
    p=f'w2/s{int(d*1000)}.wav'
    if not os.path.exists(p): sh('ffmpeg','-y','-loglevel','error','-f','lavfi','-i','anullsrc=r=24000:cl=mono','-t',str(d),p)
    return p
def out(parts,name,br='16k'):
    open('w2/c.txt','w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    r=sh('ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','w2/c.txt','-c:a','libopus','-b:a',br,'-application','voip','-ar','24000','-ac','1',f'p/{name}.opus')
    if r.stderr: print('ERR',name,r.stderr[:200])
async def main():
    for d in J['lc']:
        n=d['n']
        out([await tts(d['intro'],V['nar'])],f'{n:03d}_i')
        for k,q in enumerate(d['qs']): out([await tts(f'Number {n+k}. {q}',V['nar'])],f'{n:03d}_q{k+1}')
        if d['re']:
            parts=[]
            for sp,ac,tx in d['lines']:
                parts.append(await tts(tx,V[(sp[0],ac)])); parts.append(sil(0.45))
            out(parts[:-1],f'{n:03d}_b','24k')
        print(n,flush=True)
    for d in J['p12']:
        n=d['n']
        if d['part']==1: out([await tts(f'Number {n}. Look at the picture marked number {n} in your test book.',V['nar'])],f'{n:03d}_h')
        elif n==12:
            ls=[re.sub('<[^>]+>','',x) for x in d['s'].split('<br>')]
            parts=[await tts('Number 12.',V['nar']),sil(0.7),await tts(re.sub(r'^Q\.\s*','',ls[0]),V[('M','US')]),sil(1.0)]
            for x in ls[1:]:
                m=re.match(r'\(([ABC])\)\s*(.*)',x); parts+= [await tts(f'{m.group(1)}. {m.group(2)}',V[('W','UK')]),sil(1.0)]
            out(parts[:-1],'012_full','24k')
        else: out([await tts(f'Number {n}.',V['nar'])],f'{n:03d}_h')
    print('p12 done',flush=True)
asyncio.run(main())
sh('tar','cf','p.tar','p')
sh('bash','-c','rm -rf ch && mkdir ch && split -b 14000 -d -a 3 p.tar ch/c')
print('DONE',len(os.listdir('p')),os.path.getsize('p.tar'),len(os.listdir('ch')))
