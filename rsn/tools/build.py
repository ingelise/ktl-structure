#!/usr/bin/env python3
"""Incrementally build an rsn reasoning bundle from a governance scenario.

Runs five steps in sequence; each step is grounded in the working graph
produced by the previous steps, so derivedFrom links are inferred by the
model rather than hard-wired:

  1. UseCase             — the system being governed
  2. Evidence (1–3)      — authoritative sources for this domain
  3. RiskIdentification  — risks derived from evidence
  4. SeverityAssessment  — severity of the highest-priority risk
  5. Decision            — governance answer derived from inferences

After each step the concept(s) are written to the bundle and check.py
validates the whole bundle, so schema or SHACL errors are caught early.

  python tools/build.py --scenario "We are deploying a customer-facing LLM chatbot ..."
  python tools/build.py --scenario "..." --question "Are accuracy risks identified and rated?"
  python tools/build.py --scenario "..." --dry-run
  python tools/build.py --scenario "..." --model claude-opus-5-5

  --question   governance question the Decision should answer (optional)
  --dry-run    run all LLM steps, print the graph, write nothing
  --bundle     path to bundle directory (default: bundle/)
  --model      Anthropic model id (default: claude-haiku-4-5-20251001)

Deps: pip install instructor anthropic
"""
import sys, pathlib, re, datetime, uuid, subprocess
import yaml

ROOT      = pathlib.Path(__file__).resolve().parent.parent
RSN_BASE  = "https://example.org/rsn"
AAN_BASE  = "https://w3id.org/ai-atlas-nexus"
DEFAULT_MODEL = "claude-haiku-4-5-20251001"

try:
    import instructor
    from anthropic import Anthropic
    from pydantic import BaseModel, Field
except ImportError:
    sys.exit("Missing deps. Run: pip install instructor anthropic pydantic")

# ── draft models ──────────────────────────────────────────────────────────────

class UseCaseDraft(BaseModel):
    title:       str = Field(description="Short title for the AI system being governed")
    description: str = Field(description="1-3 sentences: system, its users, deployment context")


class EvidenceDraft(BaseModel):
    title:       str
    source:      str  = Field(description="URL of the authoritative source document")
    description: str  = Field(description="1-2 sentences: what this evidence establishes")
    aanRef:      list[str] = Field(
        default_factory=list,
        description=f"AAN IRIs this evidence relates to. Pattern: {AAN_BASE}/PLACEHOLDER/<taxonomy>/<slug>"
    )


class EvidenceBundle(BaseModel):
    items: list[EvidenceDraft] = Field(min_length=1, max_length=3)


class RiskDraft(BaseModel):
    title:       str
    about:       str  = Field(description=f"AAN IRI. Pattern: {AAN_BASE}/PLACEHOLDER/<taxonomy>/<slug>")
    rationale:   str  = Field(description="1-3 sentences: why this risk applies in this context")
    derivedFrom: list[str] = Field(
        description="Evidence IRIs from the evidence list that support this risk"
    )


class RiskBundle(BaseModel):
    items: list[RiskDraft] = Field(min_length=1, max_length=3)


class SeverityDraft(BaseModel):
    title:       str
    about:       str  = Field(description="AAN IRI of the risk entity being assessed (copy from the risk)")
    severity:    str  = Field(description="One of: negligible / low / moderate / high / critical")
    rationale:   str  = Field(description="1-3 sentences justifying the severity rating")
    derivedFrom: list[str] = Field(
        description=(
            "Must include the risk IRI being assessed AND at least one supporting evidence IRI "
            "(SHACL R6 requires a SeverityAssessment to derive from at least one Evidence)"
        )
    )


class DecisionDraft(BaseModel):
    title:       str  = Field(description="Short title, e.g. 'Questionnaire answer — accuracy risks'")
    answer:      str  = Field(description="1-3 sentences answering the governance question")
    derivedFrom: list[str] = Field(
        description="IRIs of RiskIdentification and SeverityAssessment inferences this derives from"
    )


# ── LLM steps ─────────────────────────────────────────────────────────────────

SYSTEM = """\
You are an AI risk analyst building an rsn (Reasoning Schema) reasoning bundle.
rsn is a typed knowledge graph: concepts are linked via derivedFrom and dependsOn.
Be concise and specific. Use AAN IRI placeholders for external taxonomy references."""


def _call(client, model, user_msg, response_model):
    return client.messages.create(
        model=model, max_tokens=1024, system=SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
        response_model=response_model,
    )


def step_usecase(client, model, scenario):
    return _call(client, model,
        f"Identify the primary use case for this governance scenario:\n\n{scenario}",
        UseCaseDraft)


def step_evidence(client, model, scenario, uc):
    return _call(client, model,
        f"Scenario: {scenario}\n\n"
        f"Use case: {uc['title']} — {uc.get('description', '')}\n\n"
        f"Identify 2–3 authoritative evidence sources (standards, frameworks, research) "
        f"relevant for assessing AI risks in this deployment context.",
        EvidenceBundle)


def step_risks(client, model, scenario, uc, ev_fms):
    ev_list = "\n".join(f"  {e['id']}  — {e['title']}" for e in ev_fms)
    return _call(client, model,
        f"Scenario: {scenario}\n\nUse case: {uc['title']}\n\n"
        f"Available evidence (use these exact IRIs in derivedFrom):\n{ev_list}\n\n"
        f"Identify 2–3 specific risks for this deployment. "
        f"Each risk derivedFrom must reference at least one evidence IRI from the list above.",
        RiskBundle)


def step_severity(client, model, scenario, risk_fms, ev_fms):
    risk_list = "\n".join(f"  {r['id']}  — {r['title']}  (about: {r.get('about', '?')})" for r in risk_fms)
    ev_list   = "\n".join(f"  {e['id']}  — {e['title']}" for e in ev_fms)
    return _call(client, model,
        f"Scenario: {scenario}\n\n"
        f"Identified risks:\n{risk_list}\n\n"
        f"Available evidence IRIs:\n{ev_list}\n\n"
        f"Assess the severity of the highest-priority risk. "
        f"derivedFrom MUST include: (1) the risk IRI you are assessing, "
        f"(2) at least one supporting evidence IRI from the list above.",
        SeverityDraft)


def step_decision(client, model, scenario, question, risk_fms, sv):
    inferences = "\n".join(f"  {r['id']}  — {r['title']}" for r in risk_fms)
    inferences += f"\n  {sv['id']}  — {sv['title']} (severity: {sv.get('severity', '?')})"
    q_line = f"\nGovernance question to answer: {question}" if question else ""
    return _call(client, model,
        f"Scenario: {scenario}{q_line}\n\n"
        f"Available inferences (use these exact IRIs in derivedFrom):\n{inferences}\n\n"
        f"Compose a governance Decision that answers the question. "
        f"derivedFrom must reference the relevant risk and severity IRIs listed above.",
        DecisionDraft)


# ── frontmatter assemblers ─────────────────────────────────────────────────────

def slugify(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")

def base_fm(concept_type, title, model, at, run_iri, prefix, subdir):
    slug = slugify(title)
    return {"type": concept_type,
            "id":   f"{RSN_BASE}/{subdir}/{prefix}-{slug}",
            "title": title, "status": "draft",
            "generated": {"by": f"agent:{model}", "at": at},
            "wasGeneratedBy": run_iri}


def make_uc(d, model, at, run_iri):
    fm = base_fm("UseCase", d.title, model, at, run_iri, "uc", "usecases")
    fm["description"] = d.description
    return fm


def make_ev(d, model, at, run_iri):
    fm = base_fm("Evidence", d.title, model, at, run_iri, "ev", "evidence")
    fm["source"]      = d.source
    fm["description"] = d.description
    if d.aanRef:
        fm["aanRef"]  = d.aanRef
    return fm


def make_risk(d, model, at, run_iri, valid_iris):
    fm = base_fm("RiskIdentification", d.title, model, at, run_iri, "ri", "inferences")
    fm["about"]     = d.about
    fm["rationale"] = d.rationale
    derived = [i for i in d.derivedFrom if i in valid_iris]
    if derived:
        fm["derivedFrom"] = derived
    return fm


def make_sv(d, model, at, run_iri, valid_iris):
    fm = base_fm("SeverityAssessment", d.title, model, at, run_iri, "sv", "inferences")
    fm["about"]     = d.about
    fm["severity"]  = d.severity
    fm["rationale"] = d.rationale
    derived = [i for i in d.derivedFrom if i in valid_iris]
    if derived:
        fm["derivedFrom"] = derived
    return fm


def make_dec(d, model, at, run_iri, valid_iris):
    fm = base_fm("Decision", d.title, model, at, run_iri, "dec", "decisions")
    fm["answer"]  = d.answer
    derived = [i for i in d.derivedFrom if i in valid_iris]
    if derived:
        fm["derivedFrom"] = derived
    return fm


def make_run(run_iri, model, at):
    return {"type": "RunRecord", "id": run_iri,
            "title": "build.py incremental run",
            "generated": {"by": "tool:build.py", "at": at},
            "model": model, "templateId": "tools/build.py:incremental"}


# ── I/O helpers ────────────────────────────────────────────────────────────────

def to_yaml_str(fm):
    return "---\n" + yaml.dump(fm, default_flow_style=False, allow_unicode=True, sort_keys=False) + "---\n"


def write_md(path, fm):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_yaml_str(fm))


def validate(bundle_dir):
    r = subprocess.run([sys.executable, str(ROOT / "tools/check.py"), str(bundle_dir)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


# ── main ───────────────────────────────────────────────────────────────────────

def main():
    av = sys.argv[1:]
    def flag(name): return next((av[i+1] for i, a in enumerate(av) if a == name), None)

    scenario   = flag("--scenario")
    question   = flag("--question")
    model      = flag("--model")   or DEFAULT_MODEL
    bundle_dir = pathlib.Path(flag("--bundle") or ROOT / "bundle")
    dry_run    = "--dry-run" in av

    if not scenario:
        print(__doc__); sys.exit(1)

    import os as _os
    _kw = {}
    if _os.environ.get('ANTHROPIC_AUTH_TOKEN'): _kw['auth_token'] = _os.environ['ANTHROPIC_AUTH_TOKEN']
    if _os.environ.get('ANTHROPIC_BASE_URL'):   _kw['base_url']   = _os.environ['ANTHROPIC_BASE_URL']
    client  = instructor.from_anthropic(Anthropic(**_kw))
    at      = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    short   = str(uuid.uuid4())[:8]
    run_iri = f"{RSN_BASE}/runs/{at[:10]}-build-{short}"
    written = []

    def run_step(label, fn):
        print(f"  {label}…", end=" ", flush=True)
        try:
            result = fn()
            print("✓")
            return result
        except Exception as e:
            print(f"✗\nerror: {e}", file=sys.stderr); sys.exit(1)

    def commit(fm, subdir, slug_prefix, title):
        path = bundle_dir / subdir / f"{slug_prefix}-{slugify(title)}.md"
        if not dry_run:
            write_md(path, fm)
            written.append(path)
        return fm

    print(f"building bundle with {model}…\n")

    # ── step 1: UseCase ──────────────────────────────────────────────────────
    uc_d  = run_step("[1/5] UseCase         ", lambda: step_usecase(client, model, scenario))
    uc    = commit(make_uc(uc_d, model, at, run_iri), "usecases", "uc", uc_d.title)

    valid = {uc["id"]}

    # ── step 2: Evidence ─────────────────────────────────────────────────────
    ev_b  = run_step("[2/5] Evidence        ", lambda: step_evidence(client, model, scenario, uc))
    ev_fms = []
    for d in ev_b.items:
        fm = commit(make_ev(d, model, at, run_iri), "evidence", "ev", d.title)
        ev_fms.append(fm)
        valid.add(fm["id"])
    print(f"       → {len(ev_fms)} items")

    # ── step 3: RiskIdentification ───────────────────────────────────────────
    risk_b = run_step("[3/5] Risks           ", lambda: step_risks(client, model, scenario, uc, ev_fms))
    risk_fms = []
    for d in risk_b.items:
        fm = commit(make_risk(d, model, at, run_iri, valid), "inferences", "ri", d.title)
        risk_fms.append(fm)
        valid.add(fm["id"])
    print(f"       → {len(risk_fms)} risks")

    # ── step 4: SeverityAssessment ───────────────────────────────────────────
    sv_d  = run_step("[4/5] Severity        ", lambda: step_severity(client, model, scenario, risk_fms, ev_fms))
    sv    = commit(make_sv(sv_d, model, at, run_iri, valid), "inferences", "sv", sv_d.title)
    valid.add(sv["id"])

    # ── step 5: Decision ─────────────────────────────────────────────────────
    dec_d = run_step("[5/5] Decision        ", lambda: step_decision(client, model, scenario, question, risk_fms, sv))
    dec   = commit(make_dec(dec_d, model, at, run_iri, valid), "decisions", "dec", dec_d.title)

    # RunRecord
    rr = commit(make_run(run_iri, model, at), "runs", at[:10] + "-build", short)

    # ── dependency graph summary ─────────────────────────────────────────────
    all_fms = [uc] + ev_fms + risk_fms + [sv, dec]
    print(f"\n── dependency graph {'─'*48}")
    for fm in all_fms:
        slug    = fm["id"].rsplit("/", 1)[-1]
        derived = fm.get("derivedFrom") or []
        parents = "  ←  " + ", ".join(d.rsplit("/", 1)[-1] for d in derived) if derived else ""
        print(f"  {fm['type']:22}  {slug}{parents}")

    total = len(all_fms) + 1
    if dry_run:
        print(f"\n(dry-run: {total} concepts, nothing written)")
        return

    # ── validate ─────────────────────────────────────────────────────────────
    print(f"\nwrote {len(written)} files  →  validating…")
    rc, out, err = validate(bundle_dir)
    print(out)
    if err:
        print(err, file=sys.stderr)
    sys.exit(rc)


main()
