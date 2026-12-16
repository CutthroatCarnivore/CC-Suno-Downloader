"""Preserve source metadata and make explicitly review-required extractive drafts."""
import re
def condense(text,limit=900):
    if not isinstance(text,str) or not text.strip():raise ValueError("No source prompt")
    if not 100<=limit<=1000:raise ValueError("Invalid limit")
    s=text.strip()
    if len(s)<=limit:return {"style":s,"omitted":[],"review_required":False}
    clauses=[x.strip() for x in re.split(r";\s*|\n+|(?<=[.!?])\s+(?=[A-Z])",s) if x.strip()]
    picked=[];omitted=[]
    for x in clauses:
        if len("; ".join(picked+[x]))<=limit:picked.append(x)
        else:omitted.append(x)
    if not picked:raise ValueError("No complete clause fits; manual rewrite needed")
    return {"style":"; ".join(picked),"omitted":omitted,"review_required":True}
