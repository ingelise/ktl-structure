#!/usr/bin/env python3
"""Show unconfirmed ancestors of each Decision — the curator's review queue.

Trust labels:
  draft              needs acceptance before it can support a confirmed concept
  stable-unverified  accepted but nobody has checked it yet
  stable-unchecked   automation-checked only; needs a human
  deprecated         withdrawn; confirmed concepts must not rest on this
"""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / "tools/check.py").read_text().rsplit("\nmain()", 1)[0]
ns  = {"__file__": str(ROOT / "tools/check.py")}
exec(compile(src, "check.py", "exec"), ns)
g = ns["to_graph"](ns["bundle_fms"](ROOT / "bundle"))

q = """
PREFIX prov:    <http://www.w3.org/ns/prov#>
PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX schema:  <http://schema.org/>
PREFIX lokf:    <https://w3id.org/lokf/>
PREFIX rsn:     <https://example.org/rsn/>

SELECT ?d ?anc ?trust WHERE {
  ?d a rsn:Decision .
  ?d (prov:wasDerivedFrom|dcterms:requires)+ ?anc .
  {
    ?anc schema:creativeWorkStatus "draft" .      BIND("draft"             AS ?trust)
  } UNION {
    ?anc schema:creativeWorkStatus "deprecated" . BIND("deprecated"        AS ?trust)
  } UNION {
    ?anc schema:creativeWorkStatus "stable" .
    FILTER NOT EXISTS { ?anc lokf:verified/prov:wasAssociatedWith ?any }
    BIND("stable-unverified" AS ?trust)
  } UNION {
    ?anc schema:creativeWorkStatus "stable" .
    ?anc lokf:verified/prov:wasAssociatedWith ?vb .
    FILTER NOT EXISTS {
      ?anc lokf:verified/prov:wasAssociatedWith ?hb .
      FILTER(STRSTARTS(STR(?hb), "human:"))
    }
    BIND("stable-unchecked" AS ?trust)
  }
} ORDER BY ?d ?trust ?anc"""

rows = list(g.query(q))
if not rows:
    print("All Decision ancestors are human-confirmed.")
else:
    for d, anc, trust in rows:
        print(f"{str(d).rsplit('/',1)[-1]:32} <- {str(trust):20} {str(anc).replace('https://example.org/rsn/','')}")
