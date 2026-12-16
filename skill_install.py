#!/usr/bin/env python3
"""Discover, install and verify portable skills without replacing existing agent files."""
import argparse
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory(repo=REPO):
    root = (Path(repo)/"skills").resolve(strict=True)
    result = {}
    for path in sorted(root.glob("*/SKILL.md")):
        if not path.resolve().is_relative_to(root) or path.is_symlink() or path.parent.is_symlink():
            raise ValueError("Unexpected linked skill source: "+str(path))
        name = path.parent.name
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name):
            raise ValueError("Invalid skill directory name")
        front = path.read_text(encoding="utf-8").splitlines()
        if not front or front[0] != "---":
            raise ValueError("Missing frontmatter: "+name)
        try:
            end = front.index("---",1)
        except ValueError:
            raise ValueError("Unterminated frontmatter: "+name)
        fields = {}
        for line in front[1:end]:
            if ":" in line:
                k,v = line.split(":",1)
                if k in fields:
                    raise ValueError("Duplicate frontmatter: "+name)
                fields[k] = v.strip()
        if fields.get("name") != name or not fields.get("description"):
            raise ValueError("Invalid skill metadata: "+name)
        result[name] = {"source":str(path.parent),"description":fields["description"],"sha256":digest(path)}
    if not result:
        raise ValueError("No skills discovered")
    return result

def reconcile(repo, roots, names=None, install=False):
    available = inventory(repo)
    selected = list(dict.fromkeys(names or list(available)))
    if not set(selected) <= set(available):
        raise ValueError("Unknown skill(s): "+", ".join(sorted(set(selected)-set(available))))
    results = []
    for label,root in roots.items():
        root = Path(root).expanduser()
        for name in selected:
            info = available[name]
            target = root/name
            source = Path(info["source"])
            state = "missing"
            if target.is_symlink():
                state = "verified" if target.resolve() == source.resolve() and (target/"SKILL.md").is_file() and digest(target/"SKILL.md") == info["sha256"] else "conflict"
            elif target.exists():
                # Even identical copies may be locally customized; never replace.
                state = "matching_copy" if (target/"SKILL.md").is_file() and digest(target/"SKILL.md") == info["sha256"] else "conflict"
            elif install:
                try:
                    root.mkdir(parents=True,exist_ok=True)
                    target.symlink_to(source.resolve(),target_is_directory=True)
                    state = "verified" if target.resolve() == source.resolve() and digest(target/"SKILL.md") == info["sha256"] else "conflict"
                except OSError as exc:
                    state = "conflict" if target.exists() or target.is_symlink() else "error"
            results.append({"agent":label,"skill":name,"status":state,"sha256":info["sha256"]})
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("list","check","install"))
    p.add_argument("--agent",choices=("claude","codex","both"),default="both")
    p.add_argument("--skill",action="append",help="Select a skill; repeat for multiple")
    p.add_argument("--claude-root",default=str(Path.home()/".claude/skills"))
    p.add_argument("--codex-root",default=str(Path.home()/".codex/skills"))
    a=p.parse_args()
    try:
        if a.action=="list":
            result=inventory()
            print(json.dumps({k:{"description":v["description"],"sha256":v["sha256"]} for k,v in result.items()},indent=2))
            return 0
        roots={k:v for k,v in {"claude":a.claude_root,"codex":a.codex_root}.items() if a.agent in (k,"both")}
        results=reconcile(REPO,roots,a.skill,a.action=="install")
        print(json.dumps({"results":results,"conflicts":[r for r in results if r["status"] in ("conflict","error")],"missing":sum(r["status"]=="missing" for r in results)},indent=2))
        return 1 if any(r["status"] not in ("verified","matching_copy") for r in results) else 0
    except (OSError,ValueError) as exc:
        p.exit(2,str(exc)+"\n")
if __name__=="__main__":
    raise SystemExit(main())
