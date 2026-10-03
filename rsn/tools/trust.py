#!/usr/bin/env python3
"""Propagated trust report for every concept in a bundle.

Effective trust = the weakest label across a concept and all its transitive ancestors
(via derivedFrom / dependsOn).  Lets you see at a glance which Decisions (or any other
concept) are constrained by unaccepted or unverified upstream work.

Trust order, weakest first:
  deprecated < draft < unverified < automation-checked < human-confirmed

  python tools/trust.py [bundle/]
"""
import sys, pathlib, re
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent

RANK = {
    "deprecated":         0,
    "draft":              1,
    "unverified":         2,
    "automation-checked": 3,
    "human-confirmed":    4,
}

# ── bundle loading ────────────────────────────────────────────────────────────

def load_bundle(d):
    bundle = {}
    for p in sorted(pathlib.Path(d).rglob("*.md")):
        text = p.read_text()
        m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
        if not m:
            continue
        fm = yaml.safe_load(m.group(1))
        iri = fm.get("id")
        if iri:
            bundle[iri] = fm
    return bundle  # {iri: fm}

# ── own trust label ───────────────────────────────────────────────────────────

def own_trust(fm):
    status = fm.get("status", "stable")
    if status in ("deprecated", "draft"):
        return status
    verified = fm.get("verified") or []
    if not isinstance(verified, list):
        verified = [verified]
    if not verified:
        return "unverified"
    bys = [v.get("by", "") if isinstance(v, dict) else str(v) for v in verified]
    if any(b.startswith("human:") for b in bys):
        return "human-confirmed"
    return "automation-checked"

# ── propagation ───────────────────────────────────────────────────────────────

def _weakest(bundle, iri, seen):
    if iri in seen:
        return "human-confirmed", None   # cycle guard
    seen.add(iri)
    fm = bundle.get(iri)
    if fm is None:
        return "human-confirmed", None   # external / unknown IRI, don't penalise
    label    = own_trust(fm)
    weakest  = label
    weak_src = None
    for ref in (fm.get("derivedFrom") or []) + (fm.get("dependsOn") or []):
        anc_label, anc_src = _weakest(bundle, ref, seen)
        if RANK[anc_label] < RANK[weakest]:
            weakest  = anc_label
            weak_src = anc_src or ref
    return weakest, weak_src

def effective_trust(bundle, iri):
    """Return (effective_label, weakest_ancestor_iri_or_None)."""
    fm = bundle.get(iri)
    if fm is None:
        return "human-confirmed", None
    own = own_trust(fm)
    weakest, src = _weakest(bundle, iri, set())
    return weakest, (src if weakest != own else None)

# ── report ────────────────────────────────────────────────────────────────────

LABEL_COLOR = {
    "human-confirmed":    "\033[32m",   # green
    "automation-checked": "\033[36m",   # cyan
    "unverified":         "\033[33m",   # yellow
    "draft":              "\033[35m",   # magenta
    "deprecated":         "\033[31m",   # red
}
RESET = "\033[0m"
NO_COLOR = not sys.stdout.isatty()

def colored(label):
    if NO_COLOR:
        return label
    return LABEL_COLOR.get(label, "") + label + RESET

def main():
    bundle_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "bundle"
    bundle     = load_bundle(bundle_dir)

    # Sort: Decisions first, then by type, then by slug
    type_order = {"Decision": 0, "SeverityAssessment": 1, "RiskIdentification": 2,
                  "MappingClaim": 3, "Assumption": 4, "Evidence": 5, "UseCase": 6,
                  "RunRecord": 7}
    rows = []
    for iri, fm in bundle.items():
        typ       = fm.get("type", "?")
        slug      = iri.rsplit("/", 1)[-1]
        own       = own_trust(fm)
        eff, wsrc = effective_trust(bundle, iri)
        wsrc_slug = wsrc.rsplit("/", 1)[-1] if wsrc else "—"
        rows.append((type_order.get(typ, 99), typ, slug, own, eff, wsrc_slug))
    rows.sort()

    w_slug = max(len(r[2]) for r in rows)
    w_type = max(len(r[1]) for r in rows)
    w_own  = max(len(r[3]) for r in rows)
    w_eff  = max(len(r[4]) for r in rows)

    header = (f"  {'TYPE':{w_type}}  {'CONCEPT':{w_slug}}  "
              f"{'OWN TRUST':{w_own}}  {'EFFECTIVE':{w_eff}}  WEAKEST ANCESTOR")
    print(header)
    print("  " + "-" * (len(header) - 2))

    last_type = None
    for _, typ, slug, own, eff, wsrc in rows:
        if typ != last_type and last_type is not None:
            print()
        last_type = typ
        degraded  = RANK[eff] < RANK[own]
        src_note  = f"← {wsrc} ({eff})" if degraded else ""
        print(f"  {typ:{w_type}}  {slug:{w_slug}}  "
              f"{colored(own):{w_own + (len(colored(own)) - len(own))}}  "
              f"{colored(eff):{w_eff + (len(colored(eff)) - len(eff))}}  {src_note}")

    # summary counts
    print()
    by_eff = {}
    for _, _, _, _, eff, _ in rows:
        by_eff[eff] = by_eff.get(eff, 0) + 1
    parts = [f"{colored(k)}: {v}" for k, v in sorted(by_eff.items(), key=lambda x: RANK[x[0]])]
    print("  Summary  " + "  ".join(parts))

main()
