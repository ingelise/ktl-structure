#!/usr/bin/env python3
"""Generate schema-conformant rsn concept drafts via structured generation.

Uses instructor + Anthropic to produce validated YAML-frontmatter files.
All generated concepts are status:draft with generated.by: agent:<model>.

  python tools/generate.py --type RiskIdentification --prompt "..."
  python tools/generate.py --type Evidence --prompt "..."
  python tools/generate.py --type Assumption --prompt "..."
  python tools/generate.py --type RiskIdentification --prompt "..." --dry-run
  python tools/generate.py --type RiskIdentification --prompt "..." \\
      --from https://example.org/rsn/evidence/owasp-sensitive-info-disclosure
  python tools/generate.py --type RiskIdentification --prompt "..." \\
      --model claude-opus-5-5

  --from    IRI of an existing bundle concept to use as derivedFrom context
            (may be repeated; concept frontmatter is included in the prompt)
  --dry-run print the would-be files without calling the API or writing

Deps: pip install instructor anthropic
"""
import sys, pathlib, re, datetime, uuid
import yaml

ROOT     = pathlib.Path(__file__).resolve().parent.parent
RSN_BASE = "https://example.org/rsn"
AAN_BASE = "https://w3id.org/ai-atlas-nexus"

TYPE_DIR    = {"RiskIdentification": "inferences", "Evidence": "evidence", "Assumption": "assumptions"}
TYPE_PREFIX = {"RiskIdentification": "ri",         "Evidence": "ev",       "Assumption": "as"}
DEFAULT_MODEL = "claude-haiku-4-5-20251001"

# ── structured output models ──────────────────────────────────────────────────

try:
    import instructor
    from anthropic import Anthropic
    from pydantic import BaseModel, Field
except ImportError:
    sys.exit("Missing deps. Run: pip install instructor anthropic pydantic")


class RiskIdentificationDraft(BaseModel):
    title:       str  = Field(description="Short specific title for this identified risk")
    about:       str  = Field(
        description=(
            f"AAN IRI for the risk category. Use the placeholder pattern: "
            f"{AAN_BASE}/PLACEHOLDER/<taxonomy>/<slug>  "
            f"e.g. {AAN_BASE}/PLACEHOLDER/nist-ai-rmf-genai/confabulation"
        )
    )
    rationale:   str  = Field(description="1-3 sentences explaining why this is a risk in this context")
    derivedFrom: list[str] = Field(default_factory=list,
                                   description="IRIs of Evidence concepts this derives from")


class EvidenceDraft(BaseModel):
    title:       str  = Field(description="Short title for this evidence item")
    source:      str  = Field(description="URL of the authoritative source document")
    description: str  = Field(description="1-2 sentences summarising what this evidence establishes")
    aanRef:      list[str] = Field(
        default_factory=list,
        description=f"AAN IRIs this evidence relates to. Pattern: {AAN_BASE}/PLACEHOLDER/<taxonomy>/<slug>"
    )


class AssumptionDraft(BaseModel):
    title:       str  = Field(description="Short title stating the assumption")
    description: str  = Field(
        description="1-3 sentences: the assumption, its basis, and what would invalidate it"
    )
    dependsOn:   list[str] = Field(default_factory=list,
                                   description="IRIs of concepts this assumption depends on")


MODEL_MAP = {
    "RiskIdentification": RiskIdentificationDraft,
    "Evidence":           EvidenceDraft,
    "Assumption":         AssumptionDraft,
}

SYSTEM = """\
You are an AI risk analyst writing rsn (Reasoning Schema) concept nodes for a typed
knowledge graph. rsn follows the LOKF v0.8.0 format. Produce concise, specific, factual
content grounded in the scenario given. Titles must be specific enough to distinguish
this concept from similar ones. Do not hedge or add disclaimers."""

# ── bundle helpers ────────────────────────────────────────────────────────────

def load_bundle(d):
    out = {}
    for p in pathlib.Path(d).rglob("*.md"):
        m = re.match(r"^---\n(.*?)\n---", p.read_text(), re.S)
        if m:
            fm = yaml.safe_load(m.group(1))
            if fm and fm.get("id"):
                out[fm["id"]] = fm
    return out

def lookup(bundle, iris):
    return [bundle[i] for i in iris if i in bundle]

# ── generation ────────────────────────────────────────────────────────────────

def _client():
    import os
    kwargs = {}
    if os.environ.get("ANTHROPIC_AUTH_TOKEN"): kwargs["auth_token"] = os.environ["ANTHROPIC_AUTH_TOKEN"]
    if os.environ.get("ANTHROPIC_BASE_URL"):   kwargs["base_url"]   = os.environ["ANTHROPIC_BASE_URL"]
    return instructor.from_anthropic(Anthropic(**kwargs))


def generate(concept_type, prompt, model, context_fms):
    client = _client()

    context_block = ""
    if context_fms:
        lines = ["Existing concepts available as derivedFrom context:"]
        for fm in context_fms:
            lines.append(f"  {fm['id']}  ({fm.get('type')}) — {fm.get('title')}")
        context_block = "\n".join(lines) + "\n\n"

    user_msg = (
        f"{context_block}"
        f"Generate a {concept_type} rsn concept for the following scenario:\n\n{prompt}"
    )
    return client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
        response_model=MODEL_MAP[concept_type],
    )

# ── frontmatter assembly ──────────────────────────────────────────────────────

def slugify(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def assemble(concept_type, draft, model, at, run_iri, forced_derived):
    slug   = slugify(draft.title)
    subdir = TYPE_DIR[concept_type]
    prefix = TYPE_PREFIX[concept_type]
    cid    = f"{RSN_BASE}/{subdir}/{prefix}-{slug}"

    fm = {
        "type":           concept_type,
        "id":             cid,
        "title":          draft.title,
        "status":         "draft",
        "generated":      {"by": f"agent:{model}", "at": at},
        "wasGeneratedBy": run_iri,
    }

    if concept_type == "RiskIdentification":
        fm["about"]       = draft.about
        fm["rationale"]   = draft.rationale
        derived = forced_derived or draft.derivedFrom
        if derived:
            fm["derivedFrom"] = derived

    elif concept_type == "Evidence":
        fm["source"]      = draft.source
        fm["description"] = draft.description
        if draft.aanRef:
            fm["aanRef"]  = draft.aanRef

    elif concept_type == "Assumption":
        fm["description"] = draft.description
        depends = forced_derived or draft.dependsOn
        if depends:
            fm["dependsOn"] = depends

    return fm, cid, slug


def run_fm(run_iri, model, concept_type, at):
    return {
        "type":       "RunRecord",
        "id":         run_iri,
        "title":      f"generate.py run — {concept_type}",
        "generated":  {"by": "tool:generate.py", "at": at},
        "model":      model,
        "templateId": f"tools/generate.py:{concept_type}",
    }

# ── I/O ───────────────────────────────────────────────────────────────────────

def to_yaml_str(fm):
    return "---\n" + yaml.dump(fm, default_flow_style=False, allow_unicode=True, sort_keys=False) + "---\n"

def write_md(path, fm):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_yaml_str(fm))

def validate(bundle_dir):
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "tools/check.py"), str(bundle_dir)],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip(), file=sys.stderr)
    return r.returncode

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    av = sys.argv[1:]
    def flag(name):  return next((av[i+1] for i, a in enumerate(av) if a == name), None)
    def flags(name): return [av[i+1] for i, a in enumerate(av) if a == "--from"]

    concept_type  = flag("--type")
    prompt        = flag("--prompt")
    model         = flag("--model") or DEFAULT_MODEL
    bundle_dir    = pathlib.Path(flag("--bundle") or ROOT / "bundle")
    from_iris     = flags("--from")
    dry_run       = "--dry-run" in av

    if not concept_type or not prompt:
        print(__doc__); sys.exit(1)
    if concept_type not in MODEL_MAP:
        print(f"error: --type must be one of {list(MODEL_MAP)}"); sys.exit(1)

    bundle       = load_bundle(bundle_dir)
    context_fms  = lookup(bundle, from_iris)
    missing      = [i for i in from_iris if i not in bundle]
    if missing:
        for m in missing:
            print(f"warning: --from {m!r} not found in bundle, skipping")

    print(f"generating {concept_type} with {model}…")
    at      = now_iso()
    short   = str(uuid.uuid4())[:8]
    run_iri = f"{RSN_BASE}/runs/{at[:10]}-generate-{short}"

    try:
        draft = generate(concept_type, prompt, model, context_fms)
    except Exception as e:
        print(f"error: generation failed — {e}", file=sys.stderr); sys.exit(1)

    fm, cid, slug     = assemble(concept_type, draft, model, at, run_iri, from_iris or None)
    rfm               = run_fm(run_iri, model, concept_type, at)

    prefix        = TYPE_PREFIX[concept_type]
    subdir        = TYPE_DIR[concept_type]
    concept_path  = bundle_dir / subdir / f"{prefix}-{slug}.md"
    run_path      = bundle_dir / "runs"  / f"{at[:10]}-generate-{short}.md"

    if dry_run:
        print(f"\n── concept  →  {concept_path}")
        print(to_yaml_str(fm))
        print(f"── run record  →  {run_path}")
        print(to_yaml_str(rfm))
        return

    write_md(concept_path, fm)
    write_md(run_path, rfm)
    print(f"wrote  {concept_path}")
    print(f"wrote  {run_path}")
    print()
    sys.exit(validate(bundle_dir))


main()
