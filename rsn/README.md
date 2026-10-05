# rsn: reasoning concepts for LOKF/KTL, anchored to AI Atlas Nexus

This spike demonstrates typed reasoning concepts — use cases, assumptions, evidence, inferences, and decisions — authored as plain markdown files with YAML frontmatter and validated against a two-layer schema: structural correctness via JSON Schema (generated from a LinkML definition) and semantic correctness via SHACL rules over an RDF graph built from the frontmatter using the real LOKF v0.8.0 JSON-LD context. Trust labels (human-confirmed, automation-checked, unverified) are computed at read time from `verified[].by` entries, following the Knowledge Trust Ladder (KTL) model. Reasoning concepts anchor to AI Atlas Nexus (AAN) entities by IRI, enabling the bundle to serve as a traceable, machine-verifiable audit trail of the reasoning that led to a decision.

`schema/rsn.yaml` imports `lokf.yaml` (LOKF v0.8.0); `ReasoningConcept` is a subclass of lokf's `Concept` base class, inheriting all LOKF slots (`id`, `title`, `status`, `generated`, `verified`, `derivedFrom`, `dependsOn`, and others). rsn extends the schema with domain-specific types and overrides the `by` actor pattern to accept `agent:` and `tool:` prefixes alongside LOKF's `human:` and `process:`.

Field names aligned with LOKF v0.2 / KTL.

```
schema/rsn.yaml          LinkML schema (imports lokf.yaml; ReasoningConcept is_a Concept; MatchType -> SKOS)
shapes/rsn.shacl.ttl     SHACL rules R1-R9
bundle/                  example bundle: retail-bank support bot
tests/negative/          one deliberately broken concept per rule (filename prefix = rule)
tools/check.py           structure (JSON Schema from LinkML) + meaning (SHACL); --selftest
tools/build.py           incremental bundle construction: scenario → full DAG in 5 steps
tools/generate.py        structured generation: LLM → schema-conformant draft via instructor
tools/export.py          generate RiskIdentification + MappingClaim files from a YAML spec
tools/promote.py         curator gate: list, gate-check, and promote draft concepts
tools/trust.py           propagated trust report for every concept in the bundle
tools/weakest_link.py    unconfirmed ancestors of each Decision (curator review queue)
```

Run: `pip install linkml pyshacl rdflib pyyaml jsonschema linkml-runtime instructor anthropic`, then
`python tools/check.py bundle`, `python tools/check.py --selftest`, `python tools/weakest_link.py`.

`tools/build.py` and `tools/generate.py` call the Anthropic API. Set `ANTHROPIC_AUTH_TOKEN` (or `ANTHROPIC_API_KEY`) before use; set `ANTHROPIC_BASE_URL` to override the endpoint (e.g. a claude.ai proxy).

### Incremental bundle construction

`tools/build.py` builds a complete reasoning DAG from a single natural-language scenario description, running five LLM steps in sequence. Each step receives the working graph produced by the previous steps as context, so `derivedFrom` links are inferred by the model rather than hard-wired. The bundle is the model's working memory, not a report generated at the end.

```
python tools/build.py --scenario "We are deploying a customer-facing LLM chatbot in retail banking to answer policy questions"
python tools/build.py --scenario "..." --question "Have accuracy risks been identified and rated?"
python tools/build.py --scenario "..." --dry-run
```

Steps in order:

| Step | Type | Grounds on |
|---|---|---|
| 1 | UseCase | scenario description |
| 2 | Evidence (1–3) | UseCase context |
| 3 | RiskIdentification (1–3) | Evidence IRIs |
| 4 | SeverityAssessment | Risk IRI + Evidence IRIs (R6) |
| 5 | Decision | Risk + Severity IRIs |

`check.py` validates the full bundle after every write. A SHACL or schema error in an early step stops the build immediately. `--dry-run` runs all LLM steps and prints the dependency graph without writing any files. The generated RunRecord captures the model ID, template, and timestamp for the whole session.

After the build, the full chain appears in `promote.py --list`, the trust report, and the weakest-link review queue.

### Generator

`tools/generate.py` uses constrained structured generation (instructor + Anthropic) to produce schema-conformant concept drafts directly from a natural-language prompt. The model's output is validated by Pydantic before being written, ensuring the frontmatter conforms to rsn.yaml before `check.py` runs. All generated files are `status: draft` with `generated.by: agent:<model-id>`.

```
python tools/generate.py --type RiskIdentification --prompt "The support bot may disclose account details via prompt injection"
python tools/generate.py --type Evidence --prompt "OWASP LLM Top 10 documents prompt injection as the primary risk"
python tools/generate.py --type Assumption --prompt "Users will not attempt adversarial inputs in the pilot deployment"
python tools/generate.py --type RiskIdentification --prompt "..." --dry-run
python tools/generate.py --type RiskIdentification --prompt "..." \
    --from https://example.org/rsn/evidence/owasp-sensitive-info-disclosure
```

`--from <IRI>` (repeatable) loads an existing bundle concept as derivedFrom context: its frontmatter is included in the prompt and its IRI is set as `derivedFrom` in the output. `--dry-run` prints the would-be files without calling the API or writing anything. `--model <id>` overrides the default (`claude-haiku-4-5-20251001`).

After generation, the draft appears in the curator queue (`promote.py --list`) and the trust report (`trust.py`).

### Exporter

`tools/export.py` automates step 1 — generating `RiskIdentification` and `MappingClaim` bundle files from a structured YAML spec. Each output file is written as `status: draft` with `generated.by: tool:export.py`. A human curator promotes to `stable` and adds `verified[]` entries after review.

```
python tools/export.py input.yaml [--out bundle/] [--force]
```

See `tools/export-example.yaml` for the input format. The exporter validates the output with `check.py` on completion.

### Curator gate

`tools/promote.py` enforces the R2 gate before promotion: a concept cannot be marked `stable` if any ancestor (via `derivedFrom` / `dependsOn`) is still `draft` or `deprecated`. Only a `human:` actor is accepted as the verifier.

```
python tools/promote.py --list                              # show pending + gate status
python tools/promote.py --id <iri> --by human:<id>         # promote one
python tools/promote.py --all   --by human:<id>            # promote all that pass the gate
```

After promotion, the file gains `status: stable` and a `verified[]` entry. Concepts blocked by unaccepted ancestors are reported but left as `draft`. Run `tools/trust.py` afterwards to see propagated trust across the whole bundle, and `tools/weakest_link.py` to see the review queue for downstream Decisions.

### Trust propagation

`tools/trust.py` computes the **effective trust** for every concept — the weakest label across a concept and all its transitive ancestors (`derivedFrom` / `dependsOn`):

```
deprecated < draft < unverified < automation-checked < human-confirmed
```

A concept may be `human-confirmed` in isolation but constrained to `automation-checked` if its Evidence was only tool-verified, or to `draft` if any upstream assumption is still unaccepted. The report shows own trust, effective trust, and the ancestor responsible for any degradation.

```
python tools/trust.py [bundle/]
```

## Trust model (LOKF v0.2 / KTL)

`status` stores lifecycle: `draft` | `stable` | `deprecated`.

Trust labels are computed on read from the `verified` field — a list of `{by, at}` events:

| Trust label | Condition |
|---|---|
| Human-confirmed | any `verified[].by` starts with `human:` |
| Automation-checked | `verified` present, no `human:` actor |
| Unverified | no `verified` field |
| Draft | `status: draft` |
| Deprecated | `status: deprecated` |
| Stale | `stale_after` ≤ today |

Actor pattern: `^(human|agent|tool|process):.+`

## Rules

| | |
|---|---|
| R1 | every `verified[].by` must match the actor pattern |
| R2 | a human-verified concept must not rest (transitively) on a `draft` or `deprecated` ancestor |
| R3 | agent-generated Inference/Decision must name its `wasGeneratedBy` RunRecord |
| R4 | an Assumption with any `verified` entry must have at least one `human:` verifier |
| R5 | Evidence needs a `source` URL or an `aanRef` |
| R6 | RiskIdentification / MappingClaim / SeverityAssessment derive from >=1 Evidence |
| R7 | `about` must be an AAN IRI (`https://w3id.org/ai-atlas-nexus/...`) |
| R8 | a MappingClaim cannot map an entity to itself |
| R9 | a Decision derives from >=1 Inference |

All rules R0–R9 have negative tests and pass.

## Known placeholders

- **AAN IRIs** in the bundle are invented; the real IRI scheme was not verified.
- **Bundle content** is hand-written. No real AAN run was performed.
- **JSON-LD context**: `schema/rsn.context.jsonld` merges LOKF v0.8.0 with rsn: extensions; LOKF predicates used for all shared fields, rsn: only for reasoning-specific slots.
- `stale_after` is in schema but not yet validated by SHACL.
- KTL's "edited since confirmed" label is not yet enforced.
