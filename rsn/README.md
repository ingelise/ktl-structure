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
tools/export.py          generate RiskIdentification + MappingClaim files from a YAML spec
tools/promote.py         curator gate: list, gate-check, and promote draft concepts
tools/trust.py           propagated trust report for every concept in the bundle
tools/weakest_link.py    unconfirmed ancestors of each Decision (curator review queue)
```

Run: `pip install linkml pyshacl rdflib pyyaml jsonschema linkml-runtime`, then
`python tools/check.py bundle`, `python tools/check.py --selftest`, `python tools/weakest_link.py`.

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
