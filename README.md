# rsn spike: reasoning concepts for LOKF/KTL, anchored to AI Atlas Nexus

Typed reasoning concepts — use cases, assumptions, evidence, inferences, decisions — as YAML-frontmatter markdown files, validated via JSON Schema (from a LinkML definition) and SHACL rules over an RDF graph. Trust labels are computed at read time from `verified[].by` entries following the Knowledge Trust Ladder (KTL) model. `schema/rsn.yaml` imports `lokf.yaml` (LOKF v0.8.0); `ReasoningConcept is_a lokf:Concept`.

```
rsn/schema/rsn.yaml          LinkML schema (imports lokf.yaml; ReasoningConcept is_a Concept; MatchType -> SKOS)
rsn/shapes/rsn.shacl.ttl     SHACL rules R1-R9
rsn/bundle/                  example bundle: retail-bank support bot, 18 concepts
rsn/tests/negative/          one deliberately broken concept per rule (filename prefix = rule)
rsn/tools/check.py           structure (JSON Schema from LinkML) + meaning (SHACL); --selftest
rsn/tools/build.py           incremental bundle construction: scenario → full DAG in 5 LLM steps
rsn/tools/generate.py        structured generation: LLM → schema-conformant draft via instructor + Pydantic
rsn/tools/export.py          generate RiskIdentification + MappingClaim files from a YAML spec
rsn/tools/promote.py         curator gate: list, gate-check (R2), and promote draft concepts
rsn/tools/trust.py           propagated trust report for every concept in the bundle
rsn/tools/weakest_link.py    unconfirmed ancestors of each Decision (curator review queue)
```

See [rsn/README.md](rsn/README.md) for trust model, rules, generator and builder docs, and known placeholders.

Run from `rsn/`: `pip install linkml pyshacl rdflib pyyaml jsonschema linkml-runtime instructor anthropic`, then
`python tools/check.py bundle`, `python tools/check.py --selftest`, `python tools/weakest_link.py`.

`tools/build.py` and `tools/generate.py` call the Anthropic API. Set `ANTHROPIC_AUTH_TOKEN` (or `ANTHROPIC_API_KEY`) before use; optionally set `ANTHROPIC_BASE_URL` for a custom endpoint.
