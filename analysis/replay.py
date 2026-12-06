# Cache-aware cost replay of context policies over fixed SWE-agent trajectories.
import json,sys,glob
PH=12  # placeholder tokens for a masked observation
def load(d):
    out=[]
    for f in glob.glob(d+'/*/*.traj'):
        j=json.load(open(f)); tr=j['trajectory']
        if any(not (x.get('turn_statistics') or {}).get('tokens') for x in tr): continue
        tot=[s['turn_statistics']['tokens']['raw_input']+s['turn_statistics']['tokens']['cached_input'] for s in tr]
        outs=[s['turn_statistics']['tokens']['output'] for s in tr]
        if len(tot)<2: continue
        base=tot[0]; segs=[]; obs=[]
        for t in range(len(tr)):
            d=(tot[t+1]-tot[t]) if t+1<len(tr) else (tot[t]-tot[t-1])
            d=max(d,1); o=len(str(tr[t]['observation'])); r=len(str(tr[t]['response']))+1
            segs.append(d); obs.append(int(d*o/(o+r)))
        out.append((base,segs,obs,outs))
    return out
def run(traj,policy,M=10,B=1):
    # returns uncached, cached input tokens summed over calls
    unc=cac=0
    base,segs,obs,_=traj
    prev=None  # list of per-turn token sizes in previous call's context
    for t in range(len(segs)):   # call t sees turns 0..t-1
        if policy=='raw': k=0
        else: k=max(0,((t-M)//B)*B) if t>M else 0   # turns < k masked
        ctx=[ (segs[i]-obs[i]+PH) if i<k else segs[i] for i in range(t)]
        total=base+sum(ctx)
        if prev is None: hit=0
        else:
            hit=base; 
            for a,b in zip(prev,ctx):
                if a!=b: break
                hit+=a
            hit=min(hit,base+sum(prev))
        unc+=total-hit; cac+=hit; prev=ctx
    return unc,cac
data=load(sys.argv[1]); n=len(data)
out_tok=sum(sum(x[3]) for x in data)/n
prices={'gemini-2.5-flash (cache 0.25x)':(0.25,1.0),'anthropic-style (read 0.1x, write 1.25x)':(0.1,1.25)}
rows=[('raw',dict(policy='raw')),('rolling mask M=10',dict(policy='m',M=10,B=1))]+[(f'batched mask M=10 B={b}',dict(policy='m',M=10,B=b)) for b in (5,10,20,40)]
print(f"n={n} trajectories, mean output tokens/inst={out_tok/1e3:.1f}k")
res={}
for name,kw in rows:
    u=c=0
    for tr in data:
        a,b=run(tr,**kw); u+=a; c+=b
    res[name]=(u/n,c/n)
    print(f"{name:28s} input/inst={ (u+c)/n/1e3:7.0f}k uncached={u/n/1e3:6.0f}k hit={c/(u+c):6.1%}")
for pn,(r,w) in prices.items():
    print('\n'+pn+'  input cost in uncached-token units (relative to raw)')
    rb=res['raw'][0]*w+res['raw'][1]*r
    for name,(u,c) in res.items():
        v=u*w+c*r; print(f"  {name:28s} {v/1e3:7.0f}k  {v/rb:6.2f}x raw")
