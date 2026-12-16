import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from skill_install import inventory,reconcile
with tempfile.TemporaryDirectory() as t:
    root=Path(t);repo=root/"repo";source=repo/"skills"/"example-skill";source.mkdir(parents=True)
    (source/"SKILL.md").write_text("---\nname: example-skill\ndescription: Example\n---\n# Test\n")
    roots={"claude":root/"claude","codex":root/"codex"}
    assert len(inventory(repo))==1
    assert all(r["status"]=="missing" for r in reconcile(repo,roots))
    assert not roots["claude"].exists()
    assert all(r["status"]=="verified" for r in reconcile(repo,roots,install=True))
    assert all(r["status"]=="verified" for r in reconcile(repo,roots,install=True))
    old=roots["claude"]/"example-skill";old.unlink();old.mkdir()
    (old/"SKILL.md").write_text("private custom skill")
    result=reconcile(repo,roots,install=True)
    assert result[0]["status"]=="conflict" and (old/"SKILL.md").read_text()=="private custom skill"
    (old/"SKILL.md").write_bytes((source/"SKILL.md").read_bytes())
    assert reconcile(repo,roots,install=True)[0]["status"]=="matching_copy" and not old.is_symlink()
    link=roots["codex"]/"example-skill";link.unlink();link.symlink_to(root/"absent")
    assert reconcile(repo,roots,install=True)[1]["status"]=="conflict" and link.is_symlink()
    try:reconcile(repo,roots,["unknown"],install=True);raise AssertionError("unknown name accepted")
    except ValueError:pass
    (source/"SKILL.md").write_text("---\nname: wrong-name\ndescription: Test\n---\n")
    try:inventory(repo);raise AssertionError("mismatched name accepted")
    except ValueError:pass
assert len(inventory())>=25
print("Skill discovery, installation, idempotence and conflict preservation tests passed.")
