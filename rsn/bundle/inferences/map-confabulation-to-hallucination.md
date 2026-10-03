---
type: MappingClaim
id: https://example.org/rsn/inferences/map-confabulation-to-hallucination
title: NIST "Confabulation" is a close match to IBM "Hallucination"
status: stable
verified:
- by: human:alice@example.org
  at: '2026-10-02T14:39:32Z'
generated:
  by: agent:risk-assistant
  at: 2026-10-02 09:40:00+00:00
subject: https://w3id.org/ai-atlas-nexus/PLACEHOLDER/nist-ai-rmf-genai/confabulation
object: https://w3id.org/ai-atlas-nexus/PLACEHOLDER/ibm-risk-atlas/hallucination
matchType: close
wasGeneratedBy: https://example.org/rsn/runs/2026-10-02-risk-identification-a
derivedFrom:
- https://example.org/rsn/evidence/nist-confabulation-definition
- https://example.org/rsn/evidence/ibm-hallucination-definition
rationale: Both describe confident generation of false content; NIST scope also covers
  unsupported claims.
---
