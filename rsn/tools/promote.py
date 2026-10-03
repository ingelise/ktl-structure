#!/usr/bin/env python3
"""Curator gate: review and promote draft MappingClaim / RiskIdentification concepts.

  python tools/promote.py --list [--bundle bundle/]
  python tools/promote.py --id <iri> --by human:<id> [--bundle bundle/]
  python tools/promote.py --all  --by human:<id> [--bundle bundle/]

--list  show all draft mappings and risks with gate status (ready / blocked)
--id    promote one concept: status→stable, appends a verified[] entry
--all   promote every concept that passes the gate

The gate blocks promotion if any ancestor (via derivedFrom/dependsOn) is draft or
deprecated, enforcing R2: a human-verified concept must not rest on unaccepted work.
"""
import sys, pathlib, re, datetime, subprocess
import yaml

ROOT       = pathlib.Path(__file__).resolve().parent.parent
PROMOTABLE = {"MappingClaim", "RiskIdentification"}

# ── bundle loading ────────────────────────────────────────────────────────────

def load_bundle(d):
    result = []
    for p in sorted(pathlib.Path(d).rglob("*.md")):
        text = p.read_text()
        m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
        if m:
            result.append((p, yaml.safe_load(m.group(1)), text[m.end():]))
    return result  # [(path, fm, body)]

def find(bundle, iri):
    for p, fm, body in bundle:
        if fm.get("id") == iri:
            return p, fm, body
    return None, None, None

# ── gate check ────────────────────────────────────────────────────────────────

def blocking_ancestors(bundle, iri, seen=None):
    """Return {anc_iri: status} for any draft/deprecated ancestor of iri."""
    if seen is None:
        seen = set()
    if iri in seen:
        return {}
    seen.add(iri)
    _, fm, _ = find(bundle, iri)
    if fm is None:
        return {}
    bad = {}
    for ref in (fm.get("derivedFrom") or []) + (fm.get("dependsOn") or []):
        _, anc, _ = find(bundle, ref)
        if anc:
            s = anc.get("status", "stable")
            if s in ("draft", "deprecated"):
                bad[ref] = s
            bad.update(blocking_ancestors(bundle, ref, seen))
    return bad

# ── promotion ─────────────────────────────────────────────────────────────────

def write_promoted(path, fm, body, by, now):
    verified = list(fm.get("verified") or [])
    verified.append({"by": by, "at": now})
    # rebuild with status + verified adjacent
    out = {}
    for k, v in fm.items():
        if k == "status":
            out["status"]   = "stable"
            out["verified"] = verified
        elif k != "verified":
            out[k] = v
    if "verified" not in out:   # no status field (shouldn't happen, but safe)
        out["verified"] = verified
    path.write_text("---\n" + yaml.dump(out, default_flow_style=False,
                                        allow_unicode=True, sort_keys=False) + "---\n" + body)

def validate(bundle_dir):
    r = subprocess.run([sys.executable, str(ROOT / "tools/check.py"), str(bundle_dir)],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip())
    return r.returncode

# ── commands ──────────────────────────────────────────────────────────────────

def cmd_list(bundle):
    drafts = [(p, fm, body) for p, fm, body in bundle
              if fm.get("type") in PROMOTABLE and fm.get("status") == "draft"]
    if not drafts:
        print("No draft MappingClaim or RiskIdentification concepts found.")
        return
    for _, fm, _ in drafts:
        iri     = fm.get("id", "?")
        short   = iri.rsplit("/", 1)[-1]
        bad     = blocking_ancestors(bundle, iri)
        if bad:
            reasons = ", ".join(f"{s}:{b.rsplit('/',1)[-1]}" for b, s in bad.items())
            gate    = f"BLOCKED  ({reasons})"
        else:
            gate = "ready"
        print(f"  {fm.get('type'):20}  {short:45}  {gate}")

def cmd_promote_one(bundle, iri, by, now, bundle_dir):
    p, fm, body = find(bundle, iri)
    if fm is None:
        print(f"error: {iri} not found in bundle"); sys.exit(1)
    if fm.get("type") not in PROMOTABLE:
        print(f"error: {iri!r} is type {fm.get('type')!r}, not promotable"); sys.exit(1)
    if fm.get("status") != "draft":
        print(f"skip: {iri.rsplit('/',1)[-1]} is already {fm.get('status')!r}"); return
    bad = blocking_ancestors(bundle, iri)
    if bad:
        print(f"BLOCKED: cannot promote {iri.rsplit('/',1)[-1]}")
        for b, s in bad.items():
            print(f"  {s}: {b}")
        sys.exit(1)
    write_promoted(p, fm, body, by, now)
    print(f"promoted: {iri.rsplit('/',1)[-1]}  (stable, verified by {by})")
    print()
    sys.exit(validate(bundle_dir))

def cmd_promote_all(bundle, by, now, bundle_dir):
    promoted = blocked = 0
    for p, fm, body in bundle:
        if fm.get("type") not in PROMOTABLE or fm.get("status") != "draft":
            continue
        iri = fm.get("id", "")
        bad = blocking_ancestors(bundle, iri)
        if bad:
            reasons = ", ".join(f"{s}:{b.rsplit('/',1)[-1]}" for b, s in bad.items())
            print(f"  skip (blocked): {iri.rsplit('/',1)[-1]}  — {reasons}")
            blocked += 1
        else:
            write_promoted(p, fm, body, by, now)
            print(f"  promoted: {iri.rsplit('/',1)[-1]}")
            promoted += 1
    print(f"\n{promoted} promoted, {blocked} blocked\n")
    sys.exit(validate(bundle_dir))

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    av  = sys.argv[1:]
    def flag(name):
        return next((av[i + 1] for i, a in enumerate(av) if a == name), None)

    bundle_dir = pathlib.Path(flag("--bundle") or ROOT / "bundle")
    bundle     = load_bundle(bundle_dir)
    by         = flag("--by")
    iri        = flag("--id")
    now        = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if "--list" in av:
        cmd_list(bundle)
    elif "--all" in av:
        if not by or not by.startswith("human:"):
            print("error: --all requires --by human:<id>"); sys.exit(1)
        cmd_promote_all(bundle, by, now, bundle_dir)
    elif iri:
        if not by or not by.startswith("human:"):
            print("error: --id requires --by human:<id>"); sys.exit(1)
        cmd_promote_one(bundle, iri, by, now, bundle_dir)
    else:
        print(__doc__)
        sys.exit(1)

main()
