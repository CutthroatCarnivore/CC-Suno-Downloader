"""Bounded local onset optimization; preserves measure counts and timing endpoints."""

def optimize(rows, hits, *, subdivision=12, measure=192, stream_gap=12, coverage_gap=48, passes=3):
    """Move interior steps at most one subdivision, only when a real hit is gained.

    Never increase adjacent max gap, lose local stream/coverage duration, or change
    measure count. Independent meter, footing and full chart QC are still required.
    hits is an iterable of booleans indexed by row // subdivision.
    """
    rows=list(rows); hits=list(hits)
    if subdivision<=0 or measure%subdivision or not 1<=passes<=10:raise ValueError("Invalid grid or pass limit")
    if any(r<0 or r%subdivision or r//subdivision>=len(hits) for r in rows) or any(a>=b for a,b in zip(rows,rows[1:])):raise ValueError("Invalid rows")
    source=list(rows)
    def quality(g,limit):return sum(x for x in g if x<=limit)
    def hit(r):return bool(hits[r//subdivision])
    for _ in range(passes):
        moves=0
        for i in range(1,len(rows)-1):
            r=rows[i]
            if hit(r):continue
            a,b=rows[i-1],rows[i+1]
            old=(r-a,b-r)
            options=[]
            for n in (r-subdivision,r+subdivision):
                if not a<n<b or n//measure!=r//measure or abs(n-source[i])>subdivision or not hit(n):continue
                g=(n-a,b-n)
                if max(g)>max(old):continue
                if sum(x<=stream_gap for x in g)<sum(x<=stream_gap for x in old):continue
                if quality(g,coverage_gap)<quality(old,coverage_gap):continue
                options.append((max(g),abs(g[0]-g[1]),n))
            if options:rows[i]=min(options)[2];moves+=1
        # Coordinated adjacent pair moves, assessed together, can preserve a
        # stream where either move alone would break it.
        for i in range(1,len(rows)-2):
            r,t=rows[i:i+2]
            if r//measure!=t//measure:continue
            a,b=rows[i-1],rows[i+2];old=(r-a,t-r,b-t)
            oldhits=int(hit(r))+int(hit(t));options=[]
            for n in (r-subdivision,r,r+subdivision):
                for m in (t-subdivision,t,t+subdivision):
                    if not a<n<m<b or n//measure!=r//measure or m//measure!=t//measure:continue
                    if abs(n-source[i])>subdivision or abs(m-source[i+1])>subdivision:continue
                    if int(hit(n))+int(hit(m))<=oldhits:continue
                    g=(n-a,m-n,b-m)
                    if max(g)>max(old) or sum(x<=stream_gap for x in g)<sum(x<=stream_gap for x in old) or quality(g,coverage_gap)<quality(old,coverage_gap):continue
                    options.append((-(int(hit(n))+int(hit(m))),max(g),abs(n-r)+abs(m-t),n,m))
            if options:
                _,_,_,n,m=min(options);rows[i:i+2]=[n,m];moves+=1
        if not moves:break
    return {"rows":rows,"steps":len(rows),"moved":sum(a!=b for a,b in zip(source,rows)),"actual_hits_before":sum(hit(r) for r in source),"actual_hits_after":sum(hit(r) for r in rows)}
