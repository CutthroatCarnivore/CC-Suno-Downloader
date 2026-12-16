import sys,tempfile,sqlite3,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from calibration_batch import create
from scorecard_session import Session
from collections import defaultdict,Counter
class Fake:
    ITL_UNLOCKS="unlock";GOLD={"ITL":[],"STAMINA":[]}
    @staticmethod
    def ckey(k,p,s,d):return "\t".join((k,p,s,d))
    class Scorer:
        def __init__(self,con):
            self.gold_n=Counter(ITL=1,STAMINA=1);self.info={};self.pools=defaultdict(lambda:defaultdict(set));self.active=set()
            for k,kind,pack,song,d,g in con.execute("SELECT c.key,c.kind,c.pack,c.song,c.diff,v.grams FROM charts c JOIN versions v ON c.key=v.key"):
                self.active.add(k);self.info[k]={"kind":kind,"pack":pack,"song":song,"diff":d}
                for x in json.loads(g):self.pools[pack][x].add(song)
        def score(self,k,v):
            i=self.info[k];return sum(bool(self.pools[i["pack"]].get(g,set())-{i["song"]}) for g in v["grams"])
with tempfile.TemporaryDirectory() as t:
    p=Path(t);db=p/"s.db"
    with sqlite3.connect(db) as c:
        c.executescript("CREATE TABLE charts(key TEXT PRIMARY KEY,kind,pack,song,title,artist,diff,active); CREATE TABLE versions(key,ver,hash,meter,first_seen,last_seen,metrics,grams,error,PRIMARY KEY(key,ver));")
        for pack,song,active,grams in [("p","a",1,["old"]),("p","b",1,["shared"]),("q","c",1,["other"]),("p","retired",0,["retired"])]:
            k=Fake.ckey("cc",pack,song,"Hard");c.execute("INSERT INTO charts VALUES(?,?,?,?,?,?,?,?)",(k,"cc",pack,song,song,"","Hard",active));c.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?)",(k,1,"hash","10","","","{}",json.dumps(grams),None))
    create(db,p/"batch")
    with Session(Fake,p/"batch","p") as s:
        assert s.count==2
        r={"kind":"cc","pack":"p","song":"a","charts":[{"diff":"Hard","metrics":{"x":1},"meter":10,"grams":["old","shared","other","retired"]}]}
        assert s.evaluate(r)=={"Hard":1}
        r["song"]="b";assert s.evaluate(r)=={"Hard":1};r["song"]="a";assert s.evaluate(r)=={"Hard":1}
        assert s.verify()
        try:s.evaluate({**r,"pack":"q"});raise AssertionError("Cross-pack input accepted")
        except ValueError:pass
print("Scoped session isolation, same-song exclusion, repeat scoring and scope tests passed.")
