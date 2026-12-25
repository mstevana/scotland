"""Download the Overture Maps extracts for Namibia into ./data (a few minutes, ~100 MB)."""
import os, urllib.request
from overture import connect, R
os.makedirs('data', exist_ok=True)
con = connect()
BX = "bbox.xmax > 11.5 AND bbox.xmin < 25.4 AND bbox.ymax > -29.1 AND bbox.ymin < -16.9"
ROAD_COLS = "class, connectors, road_surface, routes, bbox, ST_AsWKB(geometry) AS wkb"
JOBS = {
 'land_use': ("theme=base/type=land_use", "* EXCLUDE(geometry), ST_AsWKB(geometry) AS wkb", "subtype IN ('protected','park')"),
 'water': ("theme=base/type=water", "* EXCLUDE(geometry), ST_AsWKB(geometry) AS wkb", "names.primary IS NOT NULL OR subtype IN ('ocean','river','lake','reservoir')"),
 'division': ("theme=divisions/type=division", "* EXCLUDE(geometry), ST_AsWKB(geometry) AS wkb", "country='NA'"),
 'division_area': ("theme=divisions/type=division_area", "* EXCLUDE(geometry), ST_AsWKB(geometry) AS wkb", "country='NA' AND subtype IN ('country','region')"),
 'segment': ("theme=transportation/type=segment", ROAD_COLS, "subtype='road' AND class IN ('motorway','trunk','primary','secondary','tertiary')"),
 'segment2': ("theme=transportation/type=segment", ROAD_COLS, "subtype='road' AND class='unclassified'"),
}
for name, (path, cols, where) in JOBS.items():
    con.execute(f"COPY (SELECT {cols} FROM read_parquet('{R}/{path}/*') WHERE {BX} AND ({where})) TO 'data/{name}.parquet'")
    print(name, con.execute(f"select count(*) from 'data/{name}.parquet'").fetchone()[0])
urllib.request.urlretrieve('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson', 'data/ne_countries.geojson')
