"""Single-threaded, read-only calibration session for independent scoring of CC song candidates.
Reuses one gold calibration and target-pack phrase pool. Does not measure audio,
write the source database, or install a chart. The supplied Scorecard module
must implement the qualified scoring contract; compare with full store/rescore
before enabling on a changed Scorecard version.
"""
import copy,json,sqlite3,collections
from pathlib import Path
from calibration_batch import open_batch

class Session:
    def __init__(self,sc,batch,pack):
        if not isinstance(pack,str) or not pack:raise ValueError("Invalid pack")
        self.sc=sc;self.pack=pack
        self.db,self.digest=open_batch(batch)
        self.conn=sqlite3.connect(":memory:",uri=True)
        self.conn.executescript("""
        CREATE TABLE charts(key TEXT PRIMARY KEY, kind TEXT, pack TEXT, song TEXT, title TEXT, artist TEXT, diff TEXT, active INT DEFAULT 1);
        CREATE TABLE versions(key TEXT, ver INT, hash TEXT, meter TEXT, first_seen TEXT, last_seen TEXT, metrics TEXT, grams TEXT, error TEXT, PRIMARY KEY(key,ver));
        """)
        self.conn.execute("ATTACH DATABASE ? AS frozen",(self.db.resolve().as_uri()+"?mode=ro&immutable=1",))
        self.conn.execute("""INSERT INTO charts SELECT c.key,c.kind,c.pack,c.song,c.title,c.artist,c.diff,c.active
            FROM frozen.charts c WHERE c.active=1 AND
            ((c.kind='cc' AND c.pack=?) OR substr(c.kind,1,5)='gold:' OR (c.kind='lib' AND c.pack=?))""",(pack,sc.ITL_UNLOCKS))
        self.conn.execute("""INSERT INTO versions SELECT v.key,v.ver,v.hash,v.meter,v.first_seen,v.last_seen,v.metrics,v.grams,v.error
            FROM charts c JOIN frozen.versions v ON v.key=c.key AND v.ver=(SELECT max(z.ver) FROM frozen.versions z WHERE z.key=c.key)""")
        self.conn.commit();self.conn.execute("DETACH DATABASE frozen")
        self.scorer=sc.Scorer(self.conn)
        if any(self.scorer.gold_n[x]==0 for x in sc.GOLD):raise ValueError("Missing gold calibration")
        self.count=len(self.scorer.active)
    def evaluate(self,res):
        """Score only supplied fully measured non-gold charts, independently of previous evaluations."""
        if res.get("kind")!="cc" or res.get("pack")!=self.pack or res.get("error") or res.get("skip") or not isinstance(res.get("song"),str):raise ValueError("Candidate outside session scope")
        charts=res.get("charts",[])
        if not charts or len({c["diff"] for c in charts})!=len(charts):raise ValueError("Empty or duplicate chart measurement")
        s=copy.copy(self.scorer)
        s.info=self.scorer.info.copy()
        results={}
        for c in charts:
            if c.get("error") or not isinstance(c.get("metrics"),dict) or not c["metrics"] or not isinstance(c.get("grams"),list):raise ValueError("Incomplete fresh measurement")
            d=c["diff"];key=self.sc.ckey("cc",self.pack,res["song"],d)
            s.info[key]={"kind":"cc","pack":self.pack,"song":res["song"],"title":res.get("title") or res["song"],"diff":d}
            # full_metrics excludes this song by name, so old/new same-song
            # phrases cannot affect this song's shared-phrase score. Gold pools
            # are separate and a CC candidate never changes them.
            v={"m":c["metrics"],"meter":c.get("meter"),"grams":c["grams"]}
            results[d]=s.score(key,v)
        return results
    def verify(self):
        from calibration_snapshot import verify_snapshot
        return verify_snapshot(self.db,self.digest)
    def close(self):self.conn.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
