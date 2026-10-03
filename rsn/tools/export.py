#!/usr/bin/env python3
"""Generate RiskIdentification and MappingClaim bundle files from a YAML spec.

  python tools/export.py input.yaml [--out bundle/] [--force]

See tools/export-example.yaml for the input format.
Each output file is written as status:draft with generated.by set to tool:export.py.
Runs check.py on the output directory when done.
"""
import sys, pathlib, datetime, subprocess, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://example.org/rsn/"

def iri(path, segment):
    return f"{BASE}{path}/{segment}" if not segment.startswith("http") else segment

def slug(s):
    return s.rsplit("/", 1)[-1] if s.startswith("http") else s

def write_md(path, data, force=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    rel = path.relative_to(ROOT)
    if path.exists() and not force:
        print(f"  skip  {rel}  (exists; --force to overwrite)")
        return
    fm = yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    path.write_text(f"---\n{fm}---\n")
    print(f"  write {rel}")

def export(spec, out, now, force=False):
    run     = spec.get("run", {})
    run_id  = run.get("id", f"run-{now[:10]}")
    run_iri = iri("runs", run_id)
    run_sl  = slug(run_iri)

    write_md(out / f"runs/{run_sl}.md", {
        "type":         "RunRecord",
        "id":           run_iri,
        "title":        run.get("title", run_sl),
        "generated":    {"by": "tool:export.py", "at": now},
        "model":        run.get("model", "unspecified"),
        "templateId":   run.get("templateId", "unspecified"),
        **( {"runParameters": run["runParameters"]} if "runParameters" in run else {} ),
    }, force)

    for r in spec.get("risks", []):
        sl  = slug(r["id"])
        write_md(out / f"inferences/{sl}.md", {
            "type":           "RiskIdentification",
            "id":             iri("inferences", r["id"]),
            "title":          r["title"],
            "status":         "draft",
            "generated":      {"by": "tool:export.py", "at": now},
            "about":          r["about"],
            "wasGeneratedBy": run_iri,
            "derivedFrom":    r.get("derivedFrom", []),
            "rationale":      r["rationale"],
        }, force)

    for c in spec.get("crosswalks", []):
        sl  = slug(c["id"])
        write_md(out / f"inferences/{sl}.md", {
            "type":           "MappingClaim",
            "id":             iri("inferences", c["id"]),
            "title":          c["title"],
            "status":         "draft",
            "generated":      {"by": "tool:export.py", "at": now},
            "subject":        c["subject"],
            "object":         c["object"],
            "matchType":      c["matchType"],
            "wasGeneratedBy": run_iri,
            "derivedFrom":    c.get("derivedFrom", []),
            "rationale":      c["rationale"],
        }, force)

def main():
    force    = "--force" in sys.argv
    args     = [a for a in sys.argv[1:] if not a.startswith("--")]
    out_flag = next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--out"), None)
    if not args:
        print("usage: python tools/export.py input.yaml [--out bundle/] [--force]")
        sys.exit(1)

    now  = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out  = pathlib.Path(out_flag) if out_flag else ROOT / "bundle"
    spec = yaml.safe_load(pathlib.Path(args[0]).read_text())
    export(spec, out, now, force)

    print("\nvalidating ...")
    r = subprocess.run([sys.executable, str(ROOT / "tools/check.py"), str(out)],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip())
    sys.exit(r.returncode)

main()
