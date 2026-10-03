---
type: Assumption
id: https://example.org/rsn/neg/confirmed-by-agent
title: Assumption with a malformed verifiedBy value
status: stable
generated: {by: "agent:risk-assistant", at: "2026-10-02T11:00:00Z"}
verified:
  - {by: "not-a-valid-actor-format", at: "2026-10-02T11:05:00Z"}
---
verifiedBy value "not-a-valid-actor-format" does not match ^(human|agent|tool|process):.+; violates R1.
