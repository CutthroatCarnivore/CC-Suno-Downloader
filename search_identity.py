"""Versioned search identity helpers. No runtime mutation or job execution."""
import ast
import os
from pathlib import Path

def environment_reads(source):
    """Find literal os.environ.get(...) and os.environ[...] reads."""
    keys=set()
    def environ(node):
        return isinstance(node,ast.Attribute) and node.attr=="environ" and isinstance(node.value,ast.Name) and node.value.id=="os"
    for n in ast.walk(ast.parse(source)):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="get" and environ(n.func.value) and n.args:
            k=n.args[0]
        elif isinstance(n,ast.Subscript) and environ(n.value) and isinstance(n.ctx,ast.Load):
            k=n.slice
        else:continue
        if not isinstance(k,ast.Constant) or not isinstance(k.value,str):
            raise ValueError("Dynamic environment read; explicit identity required")
        keys.add(k.value)
    return keys

def search_context(paths,env=None,extra=()):
    env=os.environ if env is None else env
    keys=set(extra)
    for p in paths:keys.update(environment_reads(Path(p).read_text()))
    # Include absent values, so a later override invalidates the checkpoint.
    return {k:env.get(k) for k in sorted(keys) if k not in ("CC_PLAN_CACHE_KEY","BD_SC_DB")}

def checkpoint_identity(native_input,tier,prior,bounds,seeds,iters,restarts,context):
    if not native_input:raise ValueError("Native input identity required")
    # Snapshot prior plans rather than retaining a mutable caller reference.
    return {"schema":2,"native_input":native_input,"tier":tier,"prior":{k:list(v) for k,v in prior.items()},"bounds":dict(bounds),"seeds":seeds,"iters":iters,"restarts":restarts,"effective_search":dict(context)}
