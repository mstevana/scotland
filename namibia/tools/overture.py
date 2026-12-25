import duckdb, os
for k in list(os.environ):
    if k.startswith("AWS_"): del os.environ[k]
def connect():
    con = duckdb.connect()
    from duckdb_extensions import import_extension
    import_extension("httpfs", con=con); import_extension("spatial", con=con)
    con.execute("LOAD httpfs; LOAD spatial;")
    con.execute("SET ca_cert_file='/root/.ccr/ca-bundle.crt'")
    con.execute("SET s3_region='us-west-2'")
    return con
R="s3://overturemaps-us-west-2/release/2026-12-16.0"
BB="bbox.xmin BETWEEN 11.5 AND 25.4 AND bbox.ymin BETWEEN -29.1 AND -16.9"
