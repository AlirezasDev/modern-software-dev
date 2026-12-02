# Week 1 — LLM Prompting Playground (Fall 2025)

Completed solutions for CS146S Week 1 covering six core LLM prompting techniques. The full assignment specification is in [assignment.md](./assignment.md).

## Provider Setup (Gemini API & Ollama)

All six scripts share [llm_client.py](./llm_client.py), a drop-in `chat()` adapter that defaults to the **Google Gemini API** (`google-genai`, model `gemini-3.5-flash-lite`) and seamlessly falls back to local **Ollama** when `LLM_PROVIDER=ollama`.

### Quick Start (with `uv`)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -e . # or install dependencies from pyproject.toml
```

Copy `.env.example` to `.env` and set your API key:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-3.5-flash-lite
```

Run any script from the repository root:

```bash
python week1/k_shot_prompting.py
python week1/chain_of_thought.py
python week1/tool_calling.py
python week1/self_consistency_prompting.py
python week1/rag.py
python week1/reflexion.py
```

To run against local Ollama instead:

```bash
LLM_PROVIDER=ollama python week1/k_shot_prompting.py
```

---

## Completed Techniques & Verified Results

Verified with `gemini-3.5-flash-lite` via `google-genai`:

| # | Technique | Script | Prompt Design Strategy | Verified Result |
|---|-----------|--------|------------------------|-----------------|
| 1 | **K-Shot Prompting** | [k_shot_prompting.py](./k_shot_prompting.py) | 7 diverse character-reversal demonstrations (including compound technical words like `httpheader` → `redaehptth`, `statuscode` → `edocsutats`) + strict output-only constraint. | **SUCCESS** (Run 1/5: `sutatsptth`) |
| 2 | **Chain-of-Thought** | [chain_of_thought.py](./chain_of_thought.py) | Step-by-step modular exponentiation guide: check $\gcd(a, m) = 1$, apply Euler's totient $\phi(m)$, reduce exponent mod $\phi(m)$, compute via repeated squaring reducing mod $m$ at every step, end with `Answer: <number>`. | **SUCCESS** (Run 1/5: `Answer: 43`) |
| 3 | **Tool Calling** | [tool_calling.py](./tool_calling.py) | Explicit tool schema (`output_every_func_return_type`), parameter specification (`file_path`), and strict raw-JSON output format (`{"tool": ..., "args": ...}`). | **SUCCESS** (Run 1/3: valid JSON call executed against AST inspector, matched all 11 top-level functions) |
| 4 | **Self-Consistency** | [self_consistency_prompting.py](./self_consistency_prompting.py) | Structured word-problem decomposition onto a 0-to-total coordinate line with segment-sum sanity check, evaluated across 5 high-temperature (`T=1.0`) samples via majority vote. | **SUCCESS** (`Answer: 25`, **5/5** = 100% agreement) |
| 5 | **RAG** | [rag.py](./rag.py) | Keyword-overlap document retriever (`YOUR_CONTEXT_PROVIDER`) over `CORPUS` + strict grounded-generation system prompt requiring `requests.get`, `X-API-Key`, `raise_for_status()`, and returning `data["name"]`. | **SUCCESS** (Run 1/5: all required snippets verified) |
| 6 | **Reflexion** | [reflexion.py](./reflexion.py) | Structured self-reflection system prompt (`YOUR_REFLEXION_PROMPT`) and diagnostic failure-context builder (`your_build_reflexion_context`) pairing prior code with per-case failure diagnostics. | **SUCCESS** (Initial pass + verified recovery from deliberately buggy code: 3 failures → 0 failures) |

---

## Sample Verified Outputs

### Tool Calling (`week1/tool_calling.py`)
```text
Generated tool call: {'tool': 'output_every_func_return_type', 'args': {'file_path': '.../week1/tool_calling.py'}}
Generated output:
_annotation_to_str: str
_list_function_return_types: List[Tuple[str, str]]
add: int
compute_expected_output: str
execute_tool_call: str
extract_tool_call: Dict[str, Any]
greet: str
output_every_func_return_type: str
resolve_path: str
run_model_for_tool_call: Dict[str, Any]
test_your_prompt: bool
SUCCESS
```

### RAG (`week1/rag.py`)
```python
import requests


def fetch_user_name(user_id: str, api_key: str) -> str:
    """Fetches a user by ID from the API and returns only the user's name."""
    url = f"https://api.example.com/v1/users/{user_id}"
    headers = {"X-API-Key": api_key}

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    data = response.json()
    return data["name"]
```

### Reflexion Recovery Verification (`week1/reflexion.py`)
Given a deliberately incomplete `is_valid_password` (`return len(password) >= 8`, failing 3/4 tests), `apply_reflexion` produced a fully compliant implementation passing all checks (`length >= 8`, lowercase, uppercase, digit, special character in `!@#$%^&*()-_`, and no whitespace).
