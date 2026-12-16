# Install and verify reusable agent skills

This repository contains 25 portable skill definitions. They are instructions and tool workflows, not a grant of provider access. The owner's private production installation additionally has local-only skills and configuration; these must not be replaced by generic copies.

Keep the repository in a persistent location and review its code before running:

```sh
python3 skill_install.py list
python3 skill_install.py check --agent both
python3 skill_install.py install --agent both
python3 skill_install.py install --agent claude --skill cc-master-production
```

The installer creates symlinks to the canonical repository skill directories on supported systems. It never overwrites an existing directory, file, or symlink, even if a local skill has the same name. A matching independent copy is reported separately because it will not update when the source changes. A missing or conflicting installation produces a nonzero exit status. Custom directories may be selected with --claude-root and --codex-root. Existing private skills must remain intact. On systems where symlinks are unsupported or unauthorized, installation reports an error rather than bypassing local permissions.

Run check after an intentional repository update, review conflicts, and reload agent sessions as needed. This does not install native chart engines, authenticate accounts, grant tool permissions, attach images to a generation provider or start jobs.

Run `python3 tests/test_skill_install.py` to check synthetic install, repeat install and conflict preservation. The public CI suite also validates the skill frontmatter.
