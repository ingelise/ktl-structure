#!/usr/bin/env python3
"""Convert rsn-slides.html content to a PowerPoint presentation."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "rsn-slides.pptx"

# ── palette ───────────────────────────────────────────────────────────────────
BG       = RGBColor(0x13, 0x16, 0x1A)   # near-black
FG       = RGBColor(0xE8, 0xEA, 0xED)   # near-white
FGM      = RGBColor(0x8A, 0x92, 0x9E)   # muted
ACC      = RGBColor(0x60, 0xA5, 0xFA)   # blue accent
ACC2     = RGBColor(0x34, 0xD3, 0x99)   # green
CARD_BG  = RGBColor(0x1E, 0x22, 0x2A)
RULE_BG  = RGBColor(0x1E, 0x22, 0x2A)

TRUST = {
    "human-confirmed":    RGBColor(0x16, 0xA3, 0x4A),
    "automation-checked": RGBColor(0xCA, 0x8A, 0x04),
    "unverified":         RGBColor(0x64, 0x74, 0x8B),
    "draft":              RGBColor(0x9F, 0x1A, 0x1A),
    "deprecated":         RGBColor(0x3F, 0x3F, 0x46),
}

W = Inches(13.33)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

blank = prs.slide_layouts[6]  # completely blank


def add_slide():
    s = prs.slides.add_slide(blank)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    return s


def txb(slide, left, top, width, height):
    return slide.shapes.add_textbox(left, top, width, height)


def para(tf, text, size=18, bold=False, color=None, align=PP_ALIGN.LEFT, space_before=0, italic=False):
    p = tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color or FG
    return p


def slide_num_box(slide, n):
    tb = txb(slide, Inches(0.3), Inches(0.18), Inches(1.0), Inches(0.35))
    tf = tb.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = f"{n:02d}"
    r.font.size = Pt(11)
    r.font.color.rgb = FGM
    r.font.bold = True


def title_box(slide, text, top=Inches(0.55)):
    tb = txb(slide, Inches(0.5), top, Inches(12.3), Inches(1.0))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = FG


def sub_box(slide, text, top=Inches(1.6)):
    tb = txb(slide, Inches(0.5), top, Inches(12.3), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.size = Pt(14)
    r.font.color.rgb = FGM


def add_rect(slide, left, top, width, height, fill=CARD_BG, line=None):
    from pptx.util import Emu
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    return shape


def bullet_box(slide, items, left, top, width, height, size=13, color=None, bullet="•"):
    tb = txb(slide, left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for item in items:
        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()
        p.space_before = Pt(4)
        r = p.add_run()
        r.text = f"{bullet}  {item}" if bullet else item
        r.font.size = Pt(size)
        r.font.color.rgb = color or FG


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 0 — Hero / Title
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()

# eyebrow
tb = txb(s, Inches(0.5), Inches(1.2), Inches(6), Inches(0.4))
tf = tb.text_frame
r = tf.paragraphs[0].add_run()
r.text = "rsn spike · v0.2"
r.font.size = Pt(13)
r.font.color.rgb = ACC
r.font.bold = True

# main title
tb = txb(s, Inches(0.5), Inches(1.7), Inches(9), Inches(2.0))
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
r = p.add_run()
r.text = "Auditable AI Reasoning"
r.font.size = Pt(52)
r.font.bold = True
r.font.color.rgb = FG

# subtitle
tb = txb(s, Inches(0.5), Inches(3.8), Inches(9), Inches(0.8))
tf = tb.text_frame
tf.word_wrap = True
r = tf.paragraphs[0].add_run()
r.text = 'Machine-readable, trust-graded reasoning bundles for AI governance.\nWhen regulators ask “show your work” — typed concepts, linked evidence, verified by humans.'
r.font.size = Pt(16)
r.font.color.rgb = FGM

# stats
stats = [("18", "Bundle concepts"), ("9", "SHACL rules"), ("5", "Trust levels"), ("8", "CLI tools")]
for i, (n, lbl) in enumerate(stats):
    left = Inches(0.5 + i * 2.0)
    add_rect(s, left, Inches(4.9), Inches(1.7), Inches(1.3), fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, left + Inches(0.1), Inches(4.95), Inches(1.5), Inches(1.2))
    tf = tb.text_frame
    tf.word_wrap = False
    r = tf.paragraphs[0].add_run()
    r.text = n
    r.font.size = Pt(34)
    r.font.bold = True
    r.font.color.rgb = ACC
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = lbl
    r2.font.size = Pt(11)
    r2.font.color.rgb = FGM

# tags
tags = ["LOKF v0.8.0", "KTL", "AI Atlas Nexus", "LinkML", "SHACL / pyshacl", "JSON-LD / rdflib"]
tb = txb(s, Inches(0.5), Inches(6.5), Inches(12), Inches(0.5))
tf = tb.text_frame
r = tf.paragraphs[0].add_run()
r.text = "  ·  ".join(tags)
r.font.size = Pt(11)
r.font.color.rgb = FGM

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Problem
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 1)
title_box(s, "Prose AI risk documentation has gaps for machine governance")
sub_box(s, "AI risk assessments are written as PDFs, spreadsheets, and meeting notes. Three properties that limit their usefulness for automated governance:")

cards = [
    ("✗  Not validatable",
     "A machine cannot verify from prose that a required risk was assessed, that an actor pattern was followed, or that a decision rests on accepted evidence."),
    ("⌕  Not queryable",
     '"Which risks cite hallucination?" requires reading 40 pages. Cross-framework alignment (NIST ↔ OWASP ↔ IBM) means manual spreadsheet work rather than a SPARQL query.'),
    ("⟳  Not traceable",
     "A decision without a typed evidence chain offers no audit trail. “See section 3.2” is not provenance. When evidence changes, nothing downstream is automatically flagged."),
]
for i, (head, body) in enumerate(cards):
    left = Inches(0.4 + i * 4.3)
    add_rect(s, left, Inches(2.5), Inches(4.1), Inches(3.2), fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, left + Inches(0.2), Inches(2.65), Inches(3.7), Inches(3.0))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = head
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = ACC
    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    r2 = p2.add_run()
    r2.text = body
    r2.font.size = Pt(13)
    r2.font.color.rgb = FGM

add_rect(s, Inches(0.5), Inches(5.9), Inches(12.3), Inches(1.15), fill=RGBColor(0x1A,0x1E,0x28), line=ACC)
tb = txb(s, Inches(0.7), Inches(6.0), Inches(12.0), Inches(0.9))
tf = tb.text_frame
tf.word_wrap = True
r = tf.paragraphs[0].add_run()
r.text = '"A risk assessment that cannot be queried, validated, or traced to its evidence offers limited assurance to an auditor or a downstream system."'
r.font.size = Pt(13)
r.font.italic = True
r.font.color.rgb = FG

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Motivating example
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 2)
title_box(s, "The retail bank chatbot scenario")
sub_box(s, "A retail bank deploys an LLM support bot. EU AI Act Article 9 requires documented risk identification, assessment, and mitigation decisions.")

questions = [
    ("Regulator asks", "Which AI risks were identified for this system?"),
    ("Regulator asks", "How confident are you in each risk assessment?"),
    ("Regulator asks", "Was the assessment human-verified, or only tool-generated?"),
    ("rsn answers", "18 concepts. Validated in <1 s. Every claim traceable to a verified source with a computed trust label."),
]
for i, (lbl, txt) in enumerate(questions):
    top = Inches(2.4 + i * 1.1)
    is_ans = lbl == "rsn answers"
    add_rect(s, Inches(0.4), top, Inches(5.8), Inches(0.95),
             fill=RGBColor(0x1A,0x1E,0x28),
             line=ACC if is_ans else RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, Inches(0.6), top + Inches(0.05), Inches(5.5), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = lbl.upper()
    r.font.size = Pt(9)
    r.font.bold = True
    r.font.color.rgb = ACC if is_ans else FGM
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = txt
    r2.font.size = Pt(13)
    r2.font.color.rgb = FG

# decision card (right column)
add_rect(s, Inches(6.7), Inches(2.4), Inches(6.1), Inches(4.7), fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
tb = txb(s, Inches(6.9), Inches(2.55), Inches(5.7), Inches(4.3))
tf = tb.text_frame
tf.word_wrap = True
lines = [
    ("Decision  ·  draft", 11, True, ACC),
    ("Accuracy risks have been identified and rated", 14, True, FG),
    ("Yes. Hallucination and sensitive information disclosure identified; hallucination rated moderate.", 12, False, FGM),
    ("derivedFrom:  risk-hallucination · risk-pii-disclosure · severity-hallucination", 11, False, FGM),
    ("wasGeneratedBy:  run-2026-10-02-a", 11, False, FGM),
    ("⚠ Still draft: risk-pii-disclosure blocked by unconfirmed assumption retrieval-corpus-is-current", 11, False, RGBColor(0xFB,0xBF,0x24)),
]
first = True
for (text, size, bold, color) in lines:
    if first:
        p = tf.paragraphs[0]; first = False
    else:
        p = tf.add_paragraph()
    p.space_before = Pt(6)
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — Two-layer validation
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 3)
title_box(s, "Two-layer validation")
sub_box(s, "Every bundle is validated structurally (JSON Schema from LinkML) and semantically (SHACL over an RDF graph built via the LOKF JSON-LD context). Both layers must pass.")

for col, (lbl, steps) in enumerate([
    ("Layer 1 — Structure", [
        "YAML frontmatter  (bundle/**/*.md)",
        "LinkML schema  (rsn.yaml imports lokf.yaml · ReasoningConcept is_a Concept)",
        "JSON Schema  (types · required fields · enums)",
        "jsonschema.Draft7Validator",
        "✓  structural errors → []",
    ]),
    ("Layer 2 — Semantics", [
        "YAML frontmatter  (bundle/**/*.md)",
        "LOKF JSON-LD context  (rsn.context.jsonld + rdfs:subClassOf)",
        "RDF graph  (rdflib · blank-node verified[] entries)",
        "SHACL shapes R1–R9  (pyshacl · inference=\"none\")",
        "✓  conforms",
    ]),
]):
    left = Inches(0.4 + col * 6.5)
    add_rect(s, left, Inches(2.4), Inches(6.1), Inches(4.8), fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, left + Inches(0.2), Inches(2.5), Inches(5.7), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = lbl
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = ACC

    for j, step in enumerate(steps):
        is_pass = step.startswith("✓")
        top = Inches(3.0 + j * 0.78)
        fc = RGBColor(0x16,0x28,0x1E) if is_pass else RGBColor(0x1E,0x22,0x2A)
        lc = RGBColor(0x16,0xA3,0x4A) if is_pass else RGBColor(0x37,0x41,0x51)
        add_rect(s, left + Inches(0.25), top, Inches(5.6), Inches(0.65), fill=fc, line=lc)
        tb2 = txb(s, left + Inches(0.4), top + Inches(0.08), Inches(5.3), Inches(0.5))
        r2 = tb2.text_frame.paragraphs[0].add_run()
        r2.text = step
        r2.font.size = Pt(11)
        r2.font.color.rgb = RGBColor(0x4A,0xDE,0x80) if is_pass else FG

    # arrow between boxes
    if col == 0:
        tb3 = txb(s, Inches(6.55), Inches(4.6), Inches(0.4), Inches(0.4))
        r3 = tb3.text_frame.paragraphs[0].add_run()
        r3.text = "+"
        r3.font.size = Pt(22)
        r3.font.bold = True
        r3.font.color.rgb = ACC

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Concept graph
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 4)
title_box(s, "A reasoning bundle as a directed graph")
sub_box(s, "Concepts linked via derivedFrom and dependsOn form a DAG from UseCase through Evidence and Inferences to Decisions.")

NODE_COLORS = {
    "UseCase":            (RGBColor(0x1E,0x3A,0x5F), RGBColor(0x60,0xA5,0xFA)),
    "Evidence":           (RGBColor(0x14,0x38,0x29), RGBColor(0x34,0xD3,0x99)),
    "RiskIdentification": (RGBColor(0x3B,0x1C,0x1C), RGBColor(0xF8,0x71,0x71)),
    "MappingClaim":       (RGBColor(0x2D,0x20,0x45), RGBColor(0xC0,0x84,0xFC)),
    "SeverityAssessment": (RGBColor(0x37,0x28,0x10), RGBColor(0xFB,0xBF,0x24)),
    "Decision":           (RGBColor(0x1A,0x36,0x34), RGBColor(0x2D,0xD4,0xBF)),
}

nodes = [
    ("UseCase",            "retail-bank-support-bot",      Inches(4.8),  Inches(2.0)),
    ("Evidence",           "IBM: Hallucination",           Inches(1.0),  Inches(3.0)),
    ("Evidence",           "NIST: Confabulation",          Inches(4.8),  Inches(3.0)),
    ("Evidence",           "OWASP: Sensitive Info",        Inches(8.6),  Inches(3.0)),
    ("RiskIdentification", "risk-hallucination",           Inches(1.0),  Inches(4.1)),
    ("MappingClaim",       "IBM ↔ NIST (close)",           Inches(4.8),  Inches(4.1)),
    ("RiskIdentification", "risk-pii-disclosure ⚠",        Inches(8.6),  Inches(4.1)),
    ("SeverityAssessment", "Hallucination: moderate",      Inches(1.0),  Inches(5.2)),
    ("Decision",           "3 questionnaire answers",      Inches(4.4),  Inches(6.2)),
]

NW = Inches(3.5); NH = Inches(0.7)
for (ntype, label, nx, ny) in nodes:
    fc, tc = NODE_COLORS[ntype]
    add_rect(s, nx, ny, NW, NH, fill=fc, line=tc)
    tb = txb(s, nx + Inches(0.1), ny + Inches(0.03), NW - Inches(0.2), NH)
    tf = tb.text_frame
    tf.word_wrap = False
    r1 = tf.paragraphs[0].add_run()
    r1.text = ntype.upper()
    r1.font.size = Pt(8)
    r1.font.bold = True
    r1.font.color.rgb = tc
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = label
    r2.font.size = Pt(11)
    r2.font.color.rgb = FG

# legend
legend_items = list(NODE_COLORS.items())
for i, (ltype, (fc, tc)) in enumerate(legend_items):
    lx = Inches(0.4 + (i % 3) * 4.3)
    ly = Inches(7.1) if i < 3 else Inches(7.1)
    add_rect(s, lx, Inches(6.95 + (i // 3) * 0.3), Inches(0.2), Inches(0.18), fill=tc)
    tb2 = txb(s, lx + Inches(0.28), Inches(6.93 + (i // 3) * 0.3), Inches(4.0), Inches(0.25))
    r = tb2.text_frame.paragraphs[0].add_run()
    r.text = ltype
    r.font.size = Pt(10)
    r.font.color.rgb = FGM

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Trust ladder
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 5)
title_box(s, "Trust ladder")
sub_box(s, "Trust is never stored in the file. It is computed at read time from status and verified[].by. The actor prefix determines the level.")

rungs = [
    ("human-confirmed",    100, "Any verified[].by starts with human:",              "human:alice@example.org verified the claim in person"),
    ("automation-checked",  80, "Verified entries present; none start with human:",  "tool:aan-exporter confirmed the AAN entry exists"),
    ("unverified",          60, "Status is stable but no verified field",             "RunRecord entries — nobody has signed off yet"),
    ("draft",               40, "Status is draft — not yet accepted for use",         "Agent-generated; curator has not promoted it"),
    ("deprecated",          22, "Status is deprecated — withdrawn from use",          "Human-confirmed decisions must not rest on deprecated ancestors"),
]

BAR_W = Inches(12.3)
for i, (label, pct, main, eg) in enumerate(rungs):
    top = Inches(2.4 + i * 0.96)
    bar_w = BAR_W * pct / 100
    add_rect(s, Inches(0.5), top, bar_w, Inches(0.82), fill=TRUST[label])
    tb = txb(s, Inches(0.7), top + Inches(0.08), bar_w - Inches(0.3), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = False
    r1 = tf.paragraphs[0].add_run()
    r1.text = label
    r1.font.size = Pt(13)
    r1.font.bold = True
    r1.font.color.rgb = FG
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = f"{main}  ·  e.g. {eg}"
    r2.font.size = Pt(10)
    r2.font.color.rgb = RGBColor(0xE8,0xEA,0xED)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — Trust propagation
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 6)
title_box(s, "Trust propagation")
sub_box(s, "Effective trust = the weakest label across a concept and all its transitive ancestors. A risk can be human-confirmed while its Evidence was only tool-verified.")

chain = [
    ("Evidence",           "IBM: Hallucination",       "automation-checked", "automation-checked", "verified by tool:aan-exporter"),
    ("RiskIdentification", "risk-hallucination",       "human-confirmed",    "automation-checked", "⚠ constrained by ancestor"),
    ("SeverityAssessment", "severity-hallucination",   "draft",              "draft",              "⚠ self is weakest"),
    ("Decision",           "questionnaire-accuracy",   "draft",              "automation-checked", "Evidence must also be promoted to lift further"),
]

NW2 = Inches(2.9); NH2 = Inches(3.4)
for i, (ntype, name, own, eff, note) in enumerate(chain):
    lx = Inches(0.3 + i * 3.25)
    add_rect(s, lx, Inches(2.45), NW2, NH2, fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, lx + Inches(0.1), Inches(2.55), NW2 - Inches(0.2), NH2 - Inches(0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    for (txt, sz, bold, col) in [
        (ntype,       10, True,  ACC),
        (name,        12, True,  FG),
        ("own trust", 9,  False, FGM),
        (own,         11, True,  TRUST.get(own, FGM)),
        ("effective trust", 9, False, FGM),
        (eff,         11, True,  TRUST.get(eff, FGM)),
        (note,        10, False, RGBColor(0xFB,0xBF,0x24)),
    ]:
        p = tf.add_paragraph()
        p.space_before = Pt(4)
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(sz)
        r.font.bold = bold
        r.font.color.rgb = col

    if i < 3:
        tb2 = txb(s, lx + NW2 + Inches(0.07), Inches(3.9), Inches(0.25), Inches(0.4))
        r2 = tb2.text_frame.paragraphs[0].add_run()
        r2.text = "→"
        r2.font.size = Pt(20)
        r2.font.color.rgb = FGM

add_rect(s, Inches(0.5), Inches(6.0), Inches(12.3), Inches(0.9), fill=RGBColor(0x1A,0x1E,0x28), line=ACC)
tb3 = txb(s, Inches(0.7), Inches(6.1), Inches(12.0), Inches(0.7))
r3 = tb3.text_frame.paragraphs[0].add_run()
r3.text = '"You cannot claim stronger trust than your weakest evidence — no matter how carefully a human reviewed the inference."'
r3.font.size = Pt(13)
r3.font.italic = True
r3.font.color.rgb = FG

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — Curator gate
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 7)
title_box(s, "The curator gate")
sub_box(s, "Generated concepts start as draft. A curator reviews each one and promotes it to stable + human-confirmed. The gate blocks promotion if any ancestor is still draft or deprecated.")

gate_steps = [
    ("1", "Generate draft concepts — three entry points",
     [
         "python tools/build.py --scenario \"...\" [--question \"...\"]",
         "  Full DAG in 5 LLM steps: UseCase → Evidence → Risk → Severity → Decision",
         "python tools/generate.py --type RiskIdentification --prompt \"...\" [--from <IRI>]",
         "  Single schema-conformant node via constrained generation (instructor + Pydantic)",
         "python tools/export.py input.yaml",
         "  Batch-generate RiskIdentification + MappingClaim from a YAML spec",
     ]),
    ("2", "List pending review — see gate status for each",
     ["python tools/promote.py --list",
      "  Shows ready or BLOCKED (draft:ancestor-slug) for each draft concept"]),
    ("3", "Promote concepts that pass the gate",
     ["python tools/promote.py --all --by human:alice@example.org",
      "  Sets status:stable, appends verified:{by, at}. Only human: actors accepted."]),
    ("4", "Review propagated trust",
     ["python tools/trust.py",
      "  Effective trust for every concept. Highlighted = constrained by weaker ancestor."]),
    ("5", "Check the Decision review queue",
     ["python tools/weakest_link.py",
      "  SPARQL: lists every not-yet-human-confirmed ancestor of each Decision."]),
]

col_tops = [Inches(2.35), Inches(2.35), Inches(4.7), Inches(4.7), Inches(4.7)]
col_lefts = [Inches(0.35), Inches(6.85), Inches(0.35), Inches(4.5), Inches(8.65)]
col_ws = [Inches(6.1), Inches(6.1), Inches(3.8), Inches(3.8), Inches(3.8)]
col_hs = [Inches(2.05), Inches(2.05), Inches(2.4), Inches(2.4), Inches(2.4)]

for i, (num, head, cmds) in enumerate(gate_steps):
    lx, top, cw, ch = col_lefts[i], col_tops[i], col_ws[i], col_hs[i]
    add_rect(s, lx, top, cw, ch, fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, lx + Inches(0.15), top + Inches(0.1), cw - Inches(0.25), ch - Inches(0.15))
    tf = tb.text_frame
    tf.word_wrap = True
    r0 = tf.paragraphs[0].add_run()
    r0.text = f"Step {num}  ·  {head}"
    r0.font.size = Pt(12)
    r0.font.bold = True
    r0.font.color.rgb = FG
    for cmd in cmds:
        p2 = tf.add_paragraph()
        p2.space_before = Pt(3)
        r2 = p2.add_run()
        r2.text = cmd
        r2.font.size = Pt(9)
        r2.font.color.rgb = ACC if not cmd.startswith("  ") else FGM

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — Applications
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 8)
title_box(s, "Real-world applications")
sub_box(s, "Any regulated domain that generates AI-driven decisions and must justify them to an external party.")

apps = [
    ("Regulated AI deployment",
     "Banking, healthcare, and insurance teams replace narrative risk PDFs with validated, auditable bundles. Compliance evidence is queryable and machine-verifiable."),
    ("Compliance questionnaires",
     "ISO 42001 and EU AI Act Article 9 require documented answers to specific questions. rsn Decisions map directly, each with a traceable evidence chain and a computed trust level."),
    ("Cross-framework alignment",
     "MappingClaims crosswalk risks across NIST AI RMF, OWASP LLM Top 10, and IBM AI Risk Atlas. One SPARQL query shows where the same risk appears in all three frameworks."),
    ("Vendor risk assessment",
     "A vendor publishes an rsn bundle alongside their AI product. A buyer validates it with SHACL and inspects effective trust before accepting the vendor's risk claims."),
    ("Continuous monitoring",
     "stale_after dates and trust propagation enable automated re-review triggers: when evidence ages out, downstream decisions are automatically flagged as needing fresh verification."),
]

positions = [
    (Inches(0.35), Inches(2.35), Inches(6.1), Inches(2.0)),
    (Inches(6.85), Inches(2.35), Inches(6.1), Inches(2.0)),
    (Inches(0.35), Inches(4.55), Inches(4.0), Inches(2.7)),
    (Inches(4.65), Inches(4.55), Inches(4.0), Inches(2.7)),
    (Inches(8.95), Inches(4.55), Inches(4.0), Inches(2.7)),
]

for i, ((lx, top, cw, ch), (head, body)) in enumerate(zip(positions, apps)):
    add_rect(s, lx, top, cw, ch, fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, lx + Inches(0.2), top + Inches(0.15), cw - Inches(0.3), ch - Inches(0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    r1 = tf.paragraphs[0].add_run()
    r1.text = head
    r1.font.size = Pt(13)
    r1.font.bold = True
    r1.font.color.rgb = ACC
    p2 = tf.add_paragraph()
    p2.space_before = Pt(6)
    r2 = p2.add_run()
    r2.text = body
    r2.font.size = Pt(11)
    r2.font.color.rgb = FGM

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — What's built
# ══════════════════════════════════════════════════════════════════════════════
s = add_slide()
slide_num_box(s, 9)
title_box(s, "What's built")
sub_box(s, "Eight CLI tools, a LinkML schema, 9 SHACL rules, an 18-concept example bundle, and 11 negative-test fixtures. All rules pass selftest.")

tools = [
    ("tools/build.py",        "Incremental DAG from a scenario: UseCase → Evidence → Risk → Severity → Decision in 5 LLM steps"),
    ("tools/generate.py",     "Schema-conformant single draft via constrained generation (instructor + Pydantic); validates before write"),
    ("tools/export.py",       "Generate RiskIdentification + MappingClaim bundle files from a YAML spec"),
    ("tools/promote.py",      "Curator gate: list, gate-check (R2), and promote draft concepts to stable"),
    ("tools/trust.py",        "Propagated trust report — effective trust for every concept in the bundle"),
    ("tools/weakest_link.py", "SPARQL: not-yet-human-confirmed ancestors of each Decision (review queue)"),
    ("tools/check.py",        "JSON Schema + SHACL validation; --selftest runs all 11 negative fixtures"),
    ("demo.ipynb",            "Jupyter notebook: full walkthrough from bundle loading to questionnaire answers"),
]

for i, (name, desc) in enumerate(tools):
    col = i % 2
    row = i // 2
    lx = Inches(0.35 + col * 6.5)
    top = Inches(2.35 + row * 1.18)
    add_rect(s, lx, top, Inches(6.1), Inches(1.05), fill=CARD_BG, line=RGBColor(0x2D,0x33,0x3D))
    tb = txb(s, lx + Inches(0.15), top + Inches(0.1), Inches(5.8), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    r1 = tf.paragraphs[0].add_run()
    r1.text = name
    r1.font.size = Pt(12)
    r1.font.bold = True
    r1.font.color.rgb = ACC
    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = desc
    r2.font.size = Pt(11)
    r2.font.color.rgb = FGM

# next steps
add_rect(s, Inches(0.35), Inches(7.0), Inches(12.6), Inches(0.3), fill=RGBColor(0x1A,0x1E,0x28))
tb = txb(s, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.3))
r = tb.text_frame.paragraphs[0].add_run()
r.text = "Next: Real AAN IRIs  ·  Upstream registrar  ·  CI integration  ·  stale_after SHACL rule  ·  Signed commits"
r.font.size = Pt(10)
r.font.color.rgb = FGM

# ══════════════════════════════════════════════════════════════════════════════
prs.save(OUT)
print(f"wrote {OUT}")
