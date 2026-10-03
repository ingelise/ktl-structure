# rsn spike: reasoning concepts for LOKF/KTL, anchored to AI Atlas Nexus

Steps 1 (hand-built bundle) and 2 (schema + SHACL). Field names aligned with LOKF v0.2 / KTL.

```
rsn/schema/rsn.yaml          LinkML schema (types, trust enum, MatchType -> SKOS)
rsn/shapes/rsn.shacl.ttl     SHACL rules R1-R9
rsn/bundle/                  hand-authored example: retail-bank support bot, 12 concepts
rsn/tests/negative/          one deliberately broken concept per rule (filename prefix = rule)
rsn/tools/check.py           structure (JSON Schema from LinkML) + meaning (SHACL); --selftest
rsn/tools/weakest_link.py    unconfirmed ancestors of each Decision
```

See [rsn/README.md](rsn/README.md) for trust model, rules, and known placeholders.

Run from `rsn/`: `pip install linkml pyshacl rdflib pyyaml jsonschema linkml-runtime`, then
`python tools/check.py bundle`, `python tools/check.py --selftest`, `python tools/weakest_link.py`.
