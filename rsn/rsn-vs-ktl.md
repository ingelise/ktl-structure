# rsn vs knowledge-trust-ladder — feature comparison

| Feature | **knowledge-trust-ladder** | **rsn** |
|---|---|---|
| **Purpose** | General-purpose runtime for turning any repository's scattered knowledge into a maintained, trust-graded LOKF bundle | Domain schema for AI risk reasoning: typed concepts from UseCase through Evidence and Inference to Decision |
| **Relationship** | Defines the LOKF standard and KTL trust model | Domain extension of KTL; `ReasoningConcept is_a lokf:Concept`; imports `lokf.yaml` |
| **Concept types** | LOKF taxonomy: GlossaryTerm, Playbook, Reference, Policy, Dataset, Table, Explanation, Tutorial, … | Reasoning types: UseCase, Assumption, Evidence, RiskIdentification, MappingClaim, SeverityAssessment, Decision, RunRecord |
| **Schema** | `lokf.yaml` — the authoritative LinkML schema; published on PyPI as the `lokf` package | `rsn.yaml` — imports `lokf.yaml`; adds rsn-specific slots and overrides `by` actor pattern |
| **Trust model** | KTL labels (human-confirmed / automation-checked / unverified / draft / deprecated) computed from `verified[].by` | Same KTL labels, plus **trust propagation**: effective trust = minimum label across the full ancestor DAG |
| **Actor pattern** | `human:<id>`, `process:<id>`, `tool/version` | `human:<id>`, `agent:<id>`, `tool:<id>`, `process:<id>` (extended to cover AI-generated drafts) |
| **Validation** | `lokf` toolkit: `gen-json-schema`, SHACL shapes generated from LinkML | Custom `check.py`: JSON Schema + 9 hand-authored SHACL rules (R0–R9) with 11 negative fixtures |
| **Curator gate** | `knowledge-apply.sh` + GitHub Actions CI registrar; refuses forged or removed confirmations | `promote.py`: Python gate enforcing R2 (no human promotion over draft/deprecated ancestor); runs locally |
| **Concept graph** | Typed relations (`derivedFrom`, `dependsOn`, `relatedTo`, etc.) per LOKF | Directed acyclic graph; trust propagates from Evidence → Inference → Decision; SPARQL weakest-link query |
| **AI risk taxonomy anchoring** | Not present | `about` and `aanRef` fields link to AI Atlas Nexus IRIs; MappingClaim crosswalks risks across NIST / OWASP / IBM via SKOS `matchType` |
| **Generation tracking** | `generated` field (prov:Activity); `Generation` class | Inherits LOKF's `generated`; adds `RunRecord` class (prov:Activity) capturing model + templateId for agent-generated drafts |
| **Agent skills** | ktl-sidecar, ktl-librarian, ktl-curator, ktl-docent, ktl-prose | None |
| **Registrar / CI** | `knowledge-apply.sh` + `knowledge-registrar.yaml` GitHub Actions workflow | None (promote.py is a local substitute; upstream registrar integration is a known next step) |
| **Query interface** | SPARQL via `lokf` toolkit | `weakest_link.py`: SPARQL over rdflib graph; returns unconfirmed Decision ancestors |
| **Installation** | `npx skills add noelmcloughlin/knowledge-trust-ladder` or `gh skill install` | `pip install linkml pyshacl rdflib pyyaml jsonschema linkml-runtime` |
| **Obsidian support** | KTL Registrar plugin + KTL Curator plugin | None |
| **M365 Copilot** | ktl-docent-m365 packaged skill | None |
| **Demo / notebook** | Docent examples in `docs/examples/docent.md` | `demo.ipynb`: end-to-end Jupyter walkthrough |
| **Status** | Published project with releases, CI, versioning policy | Spike / proof of concept |

The key asymmetry: KTL is infrastructure — it defines the format, provides the tooling, and supplies the agent skills — while rsn is a consumer that uses KTL's LOKF foundation to model a specific domain (AI risk reasoning) that KTL's generic taxonomy does not cover.
