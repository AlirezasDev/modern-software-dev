# Evidence-Based PR Review Rubric

Consult this checklist during Step 3 of `pr-diff-review` to ground findings in concrete defect classes.

## 1. Correctness & Edge Cases
- Boundary inputs: empty arrays/strings, `0`, `null`/`undefined`/`None`, negative numbers, leap years, month-end rollovers (`Jan 31 + 1 month`), DST transitions, UTC vs. local offsets.
- Immutability contracts (critical in libraries like `dayjs`): ensure methods return new instances rather than mutating `this.$d` or shared locale objects in place.
- Off-by-one slicing, integer division, or timezone offset sign inversions (`+` vs `-`).

## 2. API & Compatibility
- Public function/method signature changes (added required params, renamed options, changed return shape) without backwards compatibility or caller updates.
- Missing exports or broken TypeScript `.d.ts` declarations when JS implementation changes.

## 3. Security & Resilience
- Injection sinks: raw SQL string interpolation, `innerHTML`, `eval`, `shell=True`.
- Secret hygiene: hardcoded API keys, tokens, or unredacted auth headers.
- Error handling: swallowed exceptions, missing status-code checks, or uncaught promise rejections.

## 4. Test Coverage
- Every bug fix should include a regression test that would fail before the fix and pass after.
- Assertions should verify observable behavior (return values, side effects, edge cases), not tautologies.
