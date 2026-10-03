# rsn — related work

## Literature

### Structured argumentation and assurance cases

The closest structural analogue to rsn is the safety assurance case tradition. rsn's DAG — UseCase → Evidence → Inference → Decision — is a typed argument graph.

**Goal Structuring Notation (GSN)** (Kelly, 1999; GSN Community Standard v3) is the most-used notation: Goals are supported by Strategies, instantiated by sub-Goals, and grounded in Evidence (Solutions). The structure is nearly identical to rsn's concept hierarchy. GSN is mandatory in aviation (DO-178C), automotive (ISO 26262), and nuclear certification and is being actively adapted to ML systems.

**Claims-Arguments-Evidence (CAE)** is a lighter variant used in UK MoD certification. Same three-layer structure.

**Assurance 2.0** (Bloomfield & Rushby, 2021 — SRI International technical report) proposes formalizing assurance cases with inductive confidence measures and explicit defeaters. This is the academic version of what rsn's trust propagation does: a weakest-link computation across a claim graph.

**AMLAS — Guidance on the Assurance of Machine Learning in Autonomous Systems** (Hawkins et al., University of York, 2021) defines a structured process with artefact types (ML Safety Requirements, Model, Verification Results, Assurance Claims) that map closely to rsn's concept types. The most actionable prior art for a next implementation.

---

### Structured AI documentation

**Model Cards for Model Reporting** (Mitchell et al., FAccT 2019) — schema for documenting ML model behaviour, intended audiences, and limitations. Flat rather than graph-structured, but the intent — auditable AI documentation — is the same.

**Datasheets for Datasets** (Gebru et al., Communications of the ACM 2021) — structured documentation for training data with a questionnaire structure. rsn's `Decision` type (answering governance questionnaire questions) is the direct equivalent.

**AI FactSheets** (Hind et al., IBM, 2019) — structured, versioned, human- and machine-readable document about an AI system for regulators and customers. IBM extended this into the AI Atlas, the source of rsn's `aanRef` anchoring.

---

### Trust propagation on graphs

**Golbeck (2006)** — Maryland dissertation and associated papers — formalized trust propagation on the Semantic Web. Core algorithm: trust of a path = minimum of edge weights; trust to a node = aggregation across paths. rsn's `RANK` table and weakest-link computation are a discrete, label-based version of Golbeck's continuous model.

**Richardson et al. (2003)** "Trust Management for the Semantic Web" (WWW 2003) — proposes encoding trust as annotated RDF triples queryable by SPARQL. rsn's `verified[].by` entries and SPARQL weakest-link query are a direct implementation of this approach.

The **Semantic Web Trust Layer** (Berners-Lee et al., Scientific American 2001) is the broader framing: provenance + digital signatures + trust as a layer above RDF/OWL.

---

### Provenance

**PROV-O** (Lebo et al., W3C Recommendation 2013) is the W3C standard for provenance on the web. rsn uses it directly: `generated` maps to `prov:wasGeneratedBy`, `derivedFrom` to `prov:wasDerivedFrom`, and `RunRecord` is a `prov:Activity`.

---

### Knowledge graphs for compliance

**Kirrane et al. (2018)** "A Scalable Consent, Transparency and Compliance Architecture" (ESWC 2018) — uses ODRL and OWL/SHACL to express and check GDPR compliance as graph queries. The compliance-checking pattern is the same as rsn's SHACL rules R1–R9.

**Palmirani et al.** — LegalRuleML (OASIS standard) and related work on legal ontologies and normative reasoning. Maps regulatory obligations to structured graph assertions validated by a reasoner.

---

### Formal argumentation theory

**Dung (1995)** "On the Acceptability of Arguments and its Fundamental Role in Nonmonotonic Reasoning" (Artificial Intelligence journal) — foundational paper for abstract argumentation frameworks. rsn's concept DAG is a monotonic argument graph rather than a Dung-style attack graph, but the theoretical grounding is the same research lineage.

**Toulmin (1958)** *The Uses of Argument* (Cambridge University Press) — defines Claim / Grounds / Warrant / Backing / Qualifier / Rebuttal. rsn's Evidence → Inference → Decision maps onto Grounds → Warrant → Claim; the trust label is the Qualifier.

---

### Agent knowledge persistence

**WikiSkill** (Google Research, arXiv 2608.27454) — agent that compiles its own experience into a persistent wiki and demonstrates that the wiki is "critical" to the skills evolved from it. Cited in the KTL README as empirical support for a governed persistent knowledge layer improving agent reliability.

---

## Publicly available code implementations

### RACK + RITE (GE Research / DARPA)
- https://github.com/ge-high-assurance/RACK
- https://github.com/ge-high-assurance/RITE
- Semantic triplestore with a certification ontology (OWL via SADL) for curating evidence from aerospace software. Typed knowledge graph, evidence provenance, constraint-based validation, automated GSN assurance case generation, human curator workflows. Structurally the closest to rsn — essentially rsn for aviation certification rather than AI governance. Lacks PROV-O and NIST/OWASP taxonomy linking.

### in-toto
- https://github.com/in-toto/in-toto
- Software supply chain integrity via signed provenance chains. Each build step records inputs/outputs with a signing actor (direct analog of rsn's `generated.by` / `verified[].by`). A layout defines which functionaries may execute which steps; the final product is accepted only if the full chain is intact — the same logic as rsn's minimum-ancestor trust. Missing: RDF/SHACL, human curator gate, concept types.

### SLSA (Supply-chain Levels for Software Artifacts)
- https://github.com/slsa-framework/slsa
- OpenSSF framework defining four trust levels (SLSA 1–4) for build provenance, explicitly propagated across dependency chains. Structurally the same model as the KTL trust ladder. Missing: knowledge graph, SHACL, curator gate.

### OntoGSN Workbench
- https://github.com/Tomas-Bueno-Momcilovic/ontogsn_workbench
- RDF/OWL-backed GSN safety cases with a SPARQL-driven in-browser triplestore (Oxigraph via WASM). Goal/Strategy/Solution nodes linked as a typed DAG — closest match in structure to rsn's concept graph. Missing: SHACL validation, PROV-O, trust propagation, curator gate.

### SSSOM / sssom-py
- https://github.com/mapping-commons/sssom
- https://github.com/mapping-commons/sssom-py
- LinkML-based standard for sharing ontological mappings with SKOS match types (`skos:exactMatch`, `skos:closeMatch`, etc.) and mapping justification metadata. rsn's `MappingClaim` type is doing exactly what SSSOM does for terminology alignment — crosswalking NIST / OWASP / IBM concepts. Could replace or ground rsn's MappingClaim directly.

### Open Policy Agent (OPA)
- https://github.com/open-policy-agent/opa
- Rego-based policy engine that validates structured JSON against declarative rules — the functional equivalent of rsn's SHACL rules R1–R9 but without the RDF graph. Used in many compliance-as-code workflows where rsn uses SHACL.

### Carneades-4
- https://github.com/carneades/carneades-4
- Go-based argumentation framework supporting structured arguments (CAES), abstract Dung semantics, and IBIS/multicriteria decision analysis. Structured evidence-linked argumentation graphs with user-definable premise labeling and argument weight (analog to trust labels). No RDF/OWL/SHACL, no provenance tracking, no AI-specific taxonomy.

### Model Card Toolkit (archived)
- https://github.com/tensorflow/model-card-toolkit
- Python toolkit for generating structured model cards (HTML/proto) documenting ML model performance, intended use, and limitations. Archived September 2024. No trust propagation, no OWL/SHACL, no provenance chain.

---

## Feature coverage

| Project | Typed KG | Trust DAG | SHACL/OWL | Curator gate | AI risk taxonomy | PROV-O | Safety case |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| RACK + RITE | ✓ | — | partial | ✓ | — | partial | ✓ |
| OntoGSN Workbench | ✓ | — | — | — | — | partial | ✓ |
| in-toto | partial | ✓ | — | ✓ | — | partial | — |
| SLSA | — | ✓ | — | — | — | partial | — |
| SSSOM | partial | — | partial | — | partial | partial | — |
| OPA | — | — | partial | — | — | — | — |
| Carneades-4 | partial | partial | — | — | — | — | partial |
| Model Card Toolkit | — | — | — | — | partial | — | — |
| **rsn** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | partial |

No single project covers all dimensions. The combination of RDF knowledge graph + minimum-ancestor trust propagation + SHACL validation + PROV-O provenance + human curator gate + AI taxonomy anchoring appears to be a novel synthesis. The nearest cluster is RACK + RITE for the knowledge graph and curation dimensions, and in-toto / SLSA for the trust propagation model.
