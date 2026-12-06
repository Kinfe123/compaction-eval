import json,sys,glob,os
root=sys.argv[1]
for d in sorted(glob.glob(root+'/*')):
    raw=cached=out=cost=calls=0; turns=[]
    for f in glob.glob(d+'/*/*.traj'):
        j=json.load(open(f)); ms=j['info'].get('model_stats',{})
        t=ms.get('tokens',{}); raw+=t.get('raw_input',0); cached+=t.get('cached_input',0); out+=t.get('output',0); cost+=ms.get('instance_cost',0); calls+=ms.get('api_calls',0)
        turns.append(len(j['trajectory']))
    n=len(turns); tot=raw+cached
    print(os.path.basename(d)[27:60], f"n={n} cost/inst=${cost/n:.3f} input/inst={tot/n/1e3:.0f}k uncached/inst={raw/n/1e3:.0f}k cache_hit={cached/tot:.1%} turns={sum(turns)/n:.1f} calls/inst={calls/n:.1f}")
