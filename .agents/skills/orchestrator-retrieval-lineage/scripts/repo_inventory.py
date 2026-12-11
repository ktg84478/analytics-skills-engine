#!/usr/bin/env python3
"""Read-only, local candidate inventory. It does not infer or certify graph edges."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess

EXTENSIONS = {".py", ".sql", ".sqlx", ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".tf", ".hcl", ".sh", ".ps1", ".md", ".rst", ".js", ".jsx", ".ts", ".tsx", ".go", ".java", ".scala", ".cs", ".rb", ".xml", ".jinja", ".j2", ".tpl", ".bicep"}
SPECIAL = {"Dockerfile", "Makefile", "Jenkinsfile", "AGENTS.md", "README"}
EXCLUDE_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".terraform", "dist", "build", "vendor"}
SECRET_NAMES = re.compile(r"(^\.env(?:\.|$)|secret|credential|password|private.?key|service.?account|token)", re.I)
MARKERS = {
    "orchestration": re.compile(r"\b(orchestrat\w*|dag|scheduler|dispatch|handler|workflow|registry|sensor|readiness|manifest)\b", re.I),
    "retrieval": re.compile(r"\b(retriev\w*|read_parquet|bigquery|duckdb|query|fetch|cache|entitlement|auth\w*)\b", re.I),
    "data_source": re.compile(r"\b(from|join|ref|source|read_parquet|list_blobs|storage\.Client)\b|gs://", re.I),
    "data_sink": re.compile(r"\b(insert\s+into|merge\s+into|create\s+(?:or\s+replace\s+)?table|export\s+data|unload|write_parquet|upload|materializ\w*)\b", re.I),
    "data_contract": re.compile(r"\b(partition\w*|cluster\w*|schema|grain|dedup\w*|unique_key|primary_key|timezone|aggregate|group\s+by)\b", re.I),
    "promotion": re.compile(r"\b(deploy\w*|promot\w*|rollback|artifact|digest|release|environment|staging|production|prod|dev|backfill|approval)\b", re.I),
}
def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.DEVNULL, timeout=20)

def safe_candidate(root, relative):
    p = Path(relative)
    if p.is_absolute() or ".." in p.parts or set(p.parts) & EXCLUDE_DIRS:
        return None, "excluded_path"
    if any(SECRET_NAMES.search(part) for part in p.parts) or p.suffix.lower() in {".pem", ".key", ".p12"}:
        return None, "sensitive_name"
    if p.suffix.lower() not in EXTENSIONS and p.name not in SPECIAL and not p.name.startswith("Dockerfile."):
        return None, "unsupported_type"
    target = root / p
    if any((root / Path(*p.parts[:i])).is_symlink() for i in range(1, len(p.parts) + 1)):
        return None, "symlink"
    if not target.is_file() or not target.resolve().is_relative_to(root):
        return None, "missing_or_external"
    return target, None

def inventory(root, max_files=5000, max_bytes=262144, max_hits=80):
    root = Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    head = git(root, "rev-parse", "HEAD").decode().strip()
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    paths = sorted(set(os.fsdecode(p) for p in git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0") if p))
    dirty = bool(git(root, "status", "--porcelain", "--untracked-files=normal"))
    records, skipped = [], {}
    scanned = 0
    def skip(reason):
        skipped[reason] = skipped.get(reason, 0) + 1
    for rel in paths:
        try:
            p, reason = safe_candidate(root, rel)
            if reason:
                skip(reason)
                continue
            if scanned >= max_files:
                skip("file_limit")
                continue
            if p.stat().st_size > max_bytes:
                skip("size_limit")
                continue
            with p.open("rb") as stream:
                raw = stream.read(max_bytes + 1)
            if len(raw) > max_bytes:
                skip("size_limit")
                continue
            if b"\0" in raw:
                skip("binary")
                continue
            source = raw.decode("utf-8")
        except (OSError, UnicodeError, ValueError):
            skip("unreadable")
            continue
        scanned += 1
        hits = {}
        truncated = []
        for category, pattern in MARKERS.items():
            lines = [i for i, line in enumerate(source.splitlines(), 1) if pattern.search(line)]
            if lines:
                hits[category] = lines[:max_hits]
                if len(lines) > max_hits:
                    truncated.append(category)
        symbols = []
        if p.suffix == ".py":
            try:
                tree = ast.parse(source)
                symbols = [{"kind": type(n).__name__, "name": n.name, "line": n.lineno}
                           for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
            except SyntaxError:
                truncated.append("python_parse_error")
        if len(symbols) > max_hits:
            truncated.append("python_symbols")
        records.append({"path": rel, "line_count": len(source.splitlines()), "candidate_markers": hits,
                        "python_symbols": symbols[:max_hits], "truncated": truncated})
    return {"branch": branch, "head": head, "dirty": dirty, "root": str(root), "discovered_files": len(paths),
            "scanned_files": scanned, "skipped_counts": skipped, "files": records,
            "warning": "Candidate index only; inspect source and resolve references to infer lineage and promotion. No cloud or runtime validation."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--max-files", type=int, default=5000)
    parser.add_argument("--max-bytes", type=int, default=262144)
    parser.add_argument("--max-hits", type=int, default=80)
    args = parser.parse_args()
    if min(args.max_files, args.max_bytes, args.max_hits) < 1:
        parser.error("limits must be positive")
    print(json.dumps(inventory(args.root, args.max_files, args.max_bytes, args.max_hits), indent=2, ensure_ascii=True))

if __name__ == "__main__":
    main()
