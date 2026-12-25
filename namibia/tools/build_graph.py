"""Step 2: turn the Overture road segments into a compact routable graph (data/graph.pkl)."""
import duckdb, json, re, math, collections, pickle
from duckdb_extensions import import_extension
import shapely
from shapely import wkb as W
from shapely.ops import substring, linemerge
from shapely.geometry import LineString
con=duckdb.connect(); import_extension("spatial", con=con); con.execute("LOAD spatial; SET geometry_always_xy=true")
na = W.loads(bytes(con.execute("select wkb from 'data/division_area.parquet' where subtype='country' and is_land limit 1").fetchone()[0]))
print('NA area', na.area, na.bounds)
pickle.dump(na, open('data/na.pkl','wb'))
nab = na.buffer(0.25)
shapely.prepare(nab)
rows = con.execute("""select class, connectors, road_surface, routes, wkb from 'data/segment.parquet'
 union all select class, connectors, road_surface, routes, wkb from 'data/segment2.parquet'""").fetchall()
CL = {'motorway':0,'trunk':0,'primary':1,'secondary':2,'tertiary':3,'unclassified':4}
PAVED={'paved','paving_stones','asphalt','concrete'}
def geolen(coords):
    t=0
    for (x1,y1),(x2,y2) in zip(coords,coords[1:]):
        p1,p2=math.radians(y1),math.radians(y2); dl=math.radians(x2-x1)
        a=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
        t+=6371.0088*2*math.asin(math.sqrt(a))
    return t
edges=[]  # (a,b,cls,paved,ref,coords)
for cls, conns, surf, routes, g in rows:
    line = W.loads(bytes(g))
    if line.geom_type!='LineString' or not nab.intersects(line): continue
    ref=None
    for r in (routes or []):
        if r['ref'] and re.match(r'^(A|B|C|D|M|MR|DR)\d+$', r['ref']): ref=r['ref']; break
    conns = sorted(conns or [], key=lambda c:c['at'])
    if len(conns)<2: continue
    for c1,c2 in zip(conns,conns[1:]):
        if c2['at']<=c1['at']: continue
        mid=(c1['at']+c2['at'])/2
        sv=None
        for s in (surf or []):
            b=s['between']
            if b is None or (b[0] is None or b[0]<=mid) and (b[1] is None or mid<=b[1]): sv=s['value']
        if sv is None or sv=='unknown': paved = CL[cls]<=1
        else: paved = sv in PAVED
        sub = line if (c1['at']==0 and c2['at']==1) else substring(line, c1['at'], c2['at'], normalized=True)
        co = list(sub.coords)
        if len(co)<2: continue
        edges.append([c1['connector_id'], c2['connector_id'], CL[cls], paved, ref, co])
print('raw edges', len(edges))
# largest component
def components(edges):
    par={}
    def f(x):
        while par.setdefault(x,x)!=x:
            par[x]=par[par[x]]; x=par[x]
        return x
    for e in edges: par[f(e[0])]=f(e[1])
    cnt=collections.Counter(f(e[0]) for e in edges)
    return f,cnt
f,cnt=components(edges)
big=cnt.most_common(1)[0][0]
print('components', len(cnt), cnt.most_common(4))
edges=[e for e in edges if f(e[0])==big]
print('edges in main comp', len(edges))
def contract(edges):
    changed=True
    while changed:
        changed=False
        adj=collections.defaultdict(list)
        for i,e in enumerate(edges):
            adj[e[0]].append(i); adj[e[1]].append(i)
        dead=set(); new=[]
        for n,ids in adj.items():
            if len(ids)!=2 or ids[0]==ids[1]: continue
            i,j=ids
            if i in dead or j in dead: continue
            a,b=edges[i],edges[j]
            if a[2:5]!=b[2:5]: continue
            ca = a[5] if a[1]==n else a[5][::-1]; sa = a[0] if a[1]==n else a[1]
            cb = b[5] if b[0]==n else b[5][::-1]; eb = b[1] if b[0]==n else b[0]
            if sa==eb: continue
            dead.add(i); dead.add(j)
            new.append([sa,eb,a[2],a[3],a[4],ca+cb[1:]]); changed=True
        edges=[e for k,e in enumerate(edges) if k not in dead]+new
    return edges
def prune(edges, maxkm):
    while True:
        deg=collections.Counter()
        for e in edges: deg[e[0]]+=1; deg[e[1]]+=1
        keep=[e for e in edges if not (e[2]==4 and (deg[e[0]]==1 or deg[e[1]]==1) and geolen(e[5])<maxkm)]
        if len(keep)==len(edges): return edges
        edges=keep
edges=contract(edges); print('contracted', len(edges))
edges=prune(edges, 3.0); edges=contract(edges); print('pruned', len(edges))
out=[]
for a,b,cls,paved,ref,co in edges:
    km=geolen(co)
    tol = 0.0005 if cls<=3 else 0.001
    s=list(LineString(co).simplify(tol, preserve_topology=False).coords)
    out.append((a,b,cls,paved,ref,km,s))
print('total km', sum(e[5] for e in out), 'points', sum(len(e[6]) for e in out))
print(collections.Counter((e[2],e[3]) for e in out))
pickle.dump(out, open('data/graph.pkl','wb'))
