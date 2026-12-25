"""Step 3: write ../basemap.js — borders, parks, pans, rivers, town labels and the road graph."""
import duckdb, json, re, math, collections, pickle
from duckdb_extensions import import_extension
import shapely
from shapely import wkb as W
from shapely.geometry import shape, box, LineString, MultiLineString, Point
from shapely.ops import linemerge
con=duckdb.connect(); import_extension("spatial", con=con); con.execute("LOAD spatial; SET geometry_always_xy=true")
na=pickle.load(open('data/na.pkl','rb'))
def enc(coords):  # coords: [(lng,lat)] -> google polyline (lat,lng) precision 5
    res=[]; pl=po=0
    for x,y in coords:
        la=round(y*1e5); lo=round(x*1e5)
        for v in (la-pl, lo-po):
            v = ~(v<<1) if v<0 else (v<<1)
            while v>=0x20:
                res.append(chr((0x20|(v&0x1f))+63)); v>>=5
            res.append(chr(v+63))
        pl,po=la,lo
    return ''.join(res)
def rings(geom, tol, minarea=0):
    g=geom.simplify(tol, preserve_topology=True)
    polys = list(g.geoms) if g.geom_type.startswith('Multi') or g.geom_type=='GeometryCollection' else [g]
    out=[]
    for p in polys:
        if p.geom_type!='Polygon' or p.is_empty or p.area<minarea: continue
        out.append(enc(list(p.exterior.coords)))
    return out
VIEW=box(8,-33,29,-13)
B={}
# neighbours land
ne=json.load(open('data/ne_countries.geojson'))
land=[]; cn=[]
for f in ne['features']:
    g=shape(f['geometry'])
    if not g.intersects(VIEW): continue
    nm=f['properties']['NAME']
    g=g.intersection(VIEW)
    if nm=='Namibia': continue
    land+=rings(g, 0.01, 0.002)
    c=g.representative_point()
    cn.append([nm, round(c.y,2), round(c.x,2)])
B['land']=land
print('neighbours', [c[0] for c in cn])
LBL={'Angola':(-15.6,15.5),'Zambia':(-16.3,24.0),'Botswana':(-21.5,22.5),'South Africa':(-29.9,20.5),'Zimbabwe':(-18.6,26.6)}
IT={'South Africa':'Sudafrica'}
B['countries']=[[IT.get(n,n),la,lo] for n,(la,lo) in LBL.items()]
B['na']=rings(na, 0.002, 0.0005)
# parks
parks=[]
KEEP=re.compile(r'(?i)national park|skeleton coast|transfrontier|waterberg plateau|cape cross|namibrand|daan viljoen|hardap')
SHORT={'Tsau ǁKhaeb (Sperrgebiet) National Park':'Tsau ǁKhaeb (Sperrgebiet)','/Ai-/Ais Richtersveld Transfrontier Park (ARTP)':'ǀAi-ǀAis / Richtersveld','Namib-Naukluft National Park':'Namib-Naukluft','Etosha National Park':'Etosha','Skeleton Coast Park':'Skeleton Coast','Dorob National Park':'Dorob','Waterberg Plateau Park':'Waterberg','Bwabwata National Park':'Bwabwata','Khaudum National Park':'Khaudum','Mudumu National Park':'Mudumu','Nkasa Rupara National Park':'Nkasa Rupara','Mangetti National Park':'Mangetti','Kgalagadi Transfrontier Park':'Kgalagadi','Chobe National Park':'Chobe','Cape Cross Seal Reserve':'Cape Cross'}
seen=set()
for n,cl,g in con.execute("select names.primary, class, wkb from 'data/land_use.parquet' where names.primary is not null and subtype='protected' order by ST_Area(ST_GeomFromWKB(wkb)) desc").fetchall():
    if not KEEP.search(n) or n in seen or 'Marine' in n: continue
    g=W.loads(bytes(g))
    if g.geom_type not in('Polygon','MultiPolygon') or not g.intersects(na.buffer(0.3)): continue
    seen.add(n)
    g=g.intersection(box(11,-30,26,-16.5)).buffer(0)
    rr=rings(g, 0.004, 0.001)
    if not rr: continue
    big=max((g.geoms if g.geom_type=='MultiPolygon' else [g]), key=lambda p:p.area)
    c=big.representative_point()
    parks.append({'n':SHORT.get(n, n.replace(' National Park','')), 'c':[round(c.y,3),round(c.x,3)], 'a':round(g.area,2), 'r':rr})
B['parks']=parks
print('parks', [(p['n'],p['a'],len(p['r'])) for p in parks])
# lakes / pans
lakes=[]
for n,g in con.execute("select names.primary, wkb from 'data/water.parquet' where subtype in ('lake','reservoir','water') and ST_GeometryType(ST_GeomFromWKB(wkb)) in ('POLYGON','MULTIPOLYGON') and ST_Area_Spheroid(ST_GeomFromWKB(wkb))>2.0e7").fetchall():
    g=W.loads(bytes(g))
    if not g.intersects(na.buffer(0.2)): continue
    pan = bool(n and re.search(r'(?i)pan\b|vlei', n))
    for r in rings(g, 0.003, 0.0002): lakes.append({'n':n or '', 'p':1 if pan else 0, 'r':r})
B['lakes']=lakes
print('lakes', [(l['n'],l['p']) for l in lakes])
# rivers
PER={'Orange River':'Orange','Orange River (Oranje)':'Orange','Cunene':'Kunene','Okavango':'Okavango','Cubango':'Okavango','Zambezi':'Zambesi','Kwando':'Kwando','Cuando':'Kwando','Chobe River':'Chobe','Linyanti':'Linyanti'}
EPH={'Fish River':'Fish River','Kuiseb':'Kuiseb','Swakop River':'Swakop','Ugab':'Ugab','Omaruru':'Omaruru','Huab':'Huab','Hoanib':'Hoanib','Hoarusib':'Hoarusib','Khan':'Khan','Nossob':'Nossob','Auob':'Auob','Omatako':'Omatako','Konkiep':'Konkiep','Tsauchab':'Tsauchab','Uniab':'Uniab','Koigab':'Koigab','Khumib':'Khumib','Löwen':'Löwen','Black Nossob':'Nossob','White Nossob':'Nossob','Olifants':'Olifants'}
rv=collections.defaultdict(list)
clipbox=na.buffer(0.6)
for n,g in con.execute("select names.primary, wkb from 'data/water.parquet' where class='river' and names.primary is not null").fetchall():
    if n not in PER and n not in EPH: continue
    g=W.loads(bytes(g))
    if g.geom_type not in('LineString','MultiLineString'): continue
    g=g.intersection(clipbox)
    if g.is_empty: continue
    key=(PER.get(n) or EPH.get(n), 1 if n in PER else 0)
    rv[key]+= list(g.geoms) if g.geom_type=='MultiLineString' else [g] if g.geom_type=='LineString' else []
rivers=[]
for (n,p),ls in rv.items():
    m=linemerge(MultiLineString(ls))
    parts=list(m.geoms) if m.geom_type=='MultiLineString' else [m]
    parts=[x.simplify(0.003) for x in parts if x.length>0.05]
    if not parts: continue
    lg=max(parts,key=lambda x:x.length); mid=lg.interpolate(0.5, normalized=True)
    rivers.append({'n':n,'p':p,'c':[round(mid.y,3),round(mid.x,3)],'l':[enc(list(x.coords)) for x in parts]})
B['rivers']=rivers
print('rivers', [(r['n'],r['p'],len(r['l'])) for r in rivers])
# towns labels
# Labels follow the TOWNS list in ../index.html; rank (0 = capital … 3 = hamlet) picks the zoom they appear at.
page=open('../index.html',encoding='utf-8').read()
block=page[page.index('const TOWNS = ['):]; block=block[:block.index('\n];')]
info={n:(cl,pop or 0) for n,cl,pop in con.execute("select names.primary, class, population from 'data/division.parquet' where subtype='locality' order by coalesce(population,0)").fetchall()}
def rank(name, noted):
    cl,pop=info.get(name,('village',0))
    if name=='Windhoek': return 0
    if cl=='city' or pop>=20000: return 1
    if cl=='town' or pop>=4000 or noted: return 2
    return 3
B['towns']=[[json.loads(n), round(float(la),4), round(float(lo),4), rank(json.loads(n), 'note:' in rest)]
            for n,la,lo,rest in re.findall(r'name:("(?:[^"\\\\]|\\\\.)*"), lat:(-?[\d.]+), lng:(-?[\d.]+)(.*)', block)]
# roads
graph=pickle.load(open('data/graph.pkl','rb'))
nid={}; nodes=[]
def node(k, xy):
    if k not in nid: nid[k]=len(nodes); nodes.append(xy)
    return nid[k]
refs=[]; refi={}
edges=[]
for a,b,cls,pv,ref,km,co in graph:
    ia=node(a,co[0]); ib=node(b,co[-1])
    if ref and ref not in refi: refi[ref]=len(refs); refs.append(ref)
    edges.append([ia, ib, cls*2+(0 if pv else 1), refi[ref] if ref else -1, round(km*100), enc(co)])
B['roads']={'refs':refs,'n':len(nodes),'edges':edges}
s="/* Namibia offline basemap + road network. Derived from Overture Maps (OpenStreetMap contributors, ODbL) and Natural Earth. Generated — do not edit by hand. */\nwindow.NAMIBIA_BASE="+json.dumps(B, ensure_ascii=False, separators=(',',':'))+";\n"
open('../basemap.js','w',encoding='utf-8').write(s)
print('basemap bytes', len(s.encode()), 'nodes', len(nodes), 'edges', len(edges), 'refs', len(refs))
