# PR Review Output Template

```markdown
## Verdict: <APPROVE | REQUEST CHANGES | COMMENT>
<1-2 sentence summary of what the diff changes and overall risk.>

### Blockers
- **`<file>:<line>`** — <Concrete defect & trigger input>.
  - *Suggested fix*: <Minimal targeted change>.

*(Or `None.` if no blockers exist.)*

### Suggestions
- **`<file>:<line>`** — <Non-blocking improvement and why it helps>.

### Verification
- `<exact command run>` → `<pass/fail summary>` (or `Not run: <reason>`)
```
