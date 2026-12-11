# Repository expert coding skill

This portable skill is separate from the deployed analytics runtime. Copy the entire directory into the target checkout's project skill directory, preserving scripts and references. Codex uses .agents/skills/; for Cursor use its supported project skill directory (e.g. .cursor/skills/). Start a new agent session and explicitly invoke orchestrator-retrieval-lineage or point the agent at SKILL.md. Do not copy source repo knowledge into a different repository.

Example first prompt:

> Use orchestrator-retrieval-lineage on the currently checked-out branch. Do a read-only discovery of the full repo. Build the orchestrator/retrieval architecture and end-to-end source-to-consumer data lineage, including metric derivations, runtime bindings and code/data/config promotion across actual environments. Cite files and line numbers, label confirmed/inferred/unresolved relationships, and identify cross-environment risks. Save a branch-specific knowledge pack under the target repo's docs/repo-context/ only; do not change application code, run production queries, deploy or push.

The Python 3.10+ helper inventories Git-tracked and nonignored untracked text candidates, symbols and marker line numbers. It does not parse full SQL, resolve environment values, infer actual runtime lineage, or access cloud systems. It excludes likely sensitive filenames, symlinks and oversized/binary files; skipped counts and truncated markers are reported. The agent must read the actual relevant files and validate graph edges. Dynamic lineage and deployment status require runtime evidence outside the static repo. The output is local and may contain sensitive paths or symbols; do not publish it unreviewed.

Local test command from target root:
```bash
python -m unittest discover -s .agents/skills/orchestrator-retrieval-lineage/tests
```

Behavioral acceptance: see references/EVALS.md.
