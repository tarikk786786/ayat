---
name: requirements-traceability
description: >-
  Maps every project requirement to code evidence, an implementation action and an acceptance test. Don’t use for prose-only rewrites.
---

# Requirements Traceability

## Procedure
1. Parse every explicit requirement into one measurable user outcome.
2. Separate mandatory, optional, quality and non-functional requirements.
3. Identify conflicts, assumptions and project-specific constraints.
4. Inspect source evidence and assign status: WORKING, PARTIAL, MOCKED, BROKEN, ABSENT or UNKNOWN.
5. Assign an action: PRESERVE, REUSE, ADAPT, EXTEND, BUILD, REPLACE, OPTIONAL, DEFER or NOT_APPLICABLE.
6. Link each row to a module owner, dependency, risk, implementation slice and acceptance test.
7. Check coverage: every requested requirement must be mapped; deferred/not-applicable entries need reasons.
8. Maintain the matrix as implementation progresses.

## Important rules
- Never assume a button or UI card means the feature is implemented.
- Do not silently omit hard requirements.
- Do not convert every catalogue item into a requirement for every project.
- Record user-specific preferences only when relevant to the current project and current request.
- Keep feature scope separate from technology selection.

Use `templates/REQUIREMENT_TRACEABILITY.md` as the starting point.
