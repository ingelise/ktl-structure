---
type: RiskIdentification
id: https://example.org/rsn/inferences/risk-prompt-injection
title: Use case is exposed to prompt injection
status: stable
verified:
- by: human:alice@example.org
  at: '2026-10-02T14:39:32Z'
generated:
  by: tool:export.py
  at: '2026-10-02T13:44:22Z'
about: https://w3id.org/ai-atlas-nexus/PLACEHOLDER/owasp-llm/prompt-injection
wasGeneratedBy: https://example.org/rsn/runs/run-example-001
derivedFrom:
- https://example.org/rsn/usecases/retail-bank-support-bot
- https://example.org/rsn/evidence/owasp-sensitive-info-disclosure
rationale: The bot accepts free-text input from customers and forwards it to the model,
  making adversarial instruction injection plausible.
---
