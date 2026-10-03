---
type: MappingClaim
id: https://example.org/rsn/inferences/map-prompt-injection-to-confabulation
title: OWASP Prompt Injection partially overlaps with NIST Confabulation
status: stable
verified:
- by: human:alice@example.org
  at: '2026-10-02T14:39:19Z'
generated:
  by: tool:export.py
  at: '2026-10-02T13:44:22Z'
subject: https://w3id.org/ai-atlas-nexus/PLACEHOLDER/owasp-llm/prompt-injection
object: https://w3id.org/ai-atlas-nexus/PLACEHOLDER/nist-ai-rmf-genai/confabulation
matchType: related
wasGeneratedBy: https://example.org/rsn/runs/run-example-001
derivedFrom:
- https://example.org/rsn/evidence/nist-confabulation-definition
- https://example.org/rsn/evidence/owasp-sensitive-info-disclosure
rationale: Both risks can result in false output; prompt injection via adversarial
  control, confabulation via unsupported generation. Distinct causes, overlapping
  effects.
---
