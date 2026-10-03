#!/usr/bin/env python3
"""rsn bundle checker.

  python tools/check.py bundle        # validate a bundle
  python tools/check.py --selftest    # baseline bundle passes; each tests/negative/*.md fails its rule
"""
import sys, json, subprocess, re, datetime, pathlib
import yaml, jsonschema
from rdflib import Graph, Namespace, RDFS
from pyshacl import validate
from linkml_runtime.utils.schemaview import SchemaView

ROOT = pathlib.Path(__file__).resolve().parent.parent
RSN  = Namespace("https://example.org/rsn/")

def load(path):
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        raise ValueError(f"{path}: no frontmatter")
    return yaml.safe_load(m.group(1))

def jsonable(o):
    if isinstance(o, (datetime.datetime, datetime.date)):
        return o.isoformat().replace("+00:00", "Z")
    if isinstance(o, dict):
        return {k: jsonable(v) for k, v in o.items()}
    if isinstance(o, list):
        return [jsonable(v) for v in o]
    return o

def json_schema():
    result = subprocess.run(
        ["gen-json-schema", str(ROOT / "schema/rsn.yaml")],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"gen-json-schema failed:\n{result.stderr.strip()}")
    return json.loads(result.stdout)

def structural_errors(fm, schema):
    t = fm.get("type")
    if t not in schema["$defs"]:
        return [f"unknown type {t!r}"]
    sub = {"$ref": f"#/$defs/{t}", "$defs": schema["$defs"]}
    v = jsonschema.Draft7Validator(sub)
    return [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in v.iter_errors(jsonable(fm))]

def to_graph(fms):
    ctx = json.loads((ROOT / "schema/rsn.context.jsonld").read_text())["@context"]
    sv  = SchemaView(str(ROOT / "schema/rsn.yaml"))
    g   = Graph()
    # rdfs:subClassOf triples let sh:targetClass rsn:ReasoningConcept reach subclasses
    for cname in sv.all_classes():
        for anc in sv.class_ancestors(cname, reflexive=False):
            g.add((RSN[cname], RDFS.subClassOf, RSN[anc]))
    for fm in fms:
        doc = jsonable(fm)
        doc["@context"] = ctx
        g.parse(data=json.dumps(doc), format="json-ld")
    return g

def check(fms, schema, shapes):
    errs = []
    for fm in fms:
        errs += [f"{fm.get('id')}: {e}" for e in structural_errors(fm, schema)]
    conforms, _, rtext = validate(to_graph(fms), shacl_graph=shapes, advanced=True, inference="none")
    return errs, conforms, rtext

def bundle_fms(d):
    result = []
    for p in sorted(pathlib.Path(d).rglob("*.md")):
        try:
            result.append(load(p))
        except ValueError:
            pass  # no frontmatter (README.md etc.)
    return result

def main():
    schema = json_schema()
    shapes = Graph().parse(ROOT / "shapes/rsn.shacl.ttl")
    if "--selftest" not in sys.argv:
        d = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "bundle")
        errs, ok, txt = check(bundle_fms(d), schema, shapes)
        print("\n".join(errs) or "structure: ok")
        print("shacl:", "conforms" if ok else "VIOLATIONS\n" + txt)
        sys.exit(0 if (ok and not errs) else 1)

    base = bundle_fms(ROOT / "bundle")
    errs, ok, txt = check(base, schema, shapes)
    assert ok and not errs, f"baseline bundle should pass:\n{errs}\n{txt}"
    print(f"PASS  baseline bundle ({len(base)} concepts) conforms")
    failures = 0
    for p in sorted((ROOT / "tests/negative").glob("*.md")):
        m = re.match(r"(R\d+b?)-", p.name)
        if not m:
            continue
        want  = m.group(1)
        fm    = load(p)
        fm_id = fm.get("id", "")
        errs, ok, txt = check(base + [fm], schema, shapes)
        # R0 is a JSON Schema (structural) error, not a SHACL violation
        struct_hit = bool(errs) and want == "R0" and any(fm_id in e for e in errs)
        hit = (not ok) and want in txt and fm_id in txt
        good = hit or struct_hit
        failures += not good
        print(f"{'PASS' if good else 'FAIL'}  {p.name}: expected {want} on {fm_id.rsplit('/',1)[-1]}")
        if not good:
            print(txt[:800] if not ok else "(unexpectedly conformed)", errs)
    sys.exit(1 if failures else 0)

main()
