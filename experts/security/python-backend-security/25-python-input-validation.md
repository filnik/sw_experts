# Python Input Validation & Mass Assignment

> **Category**: python-backend-security · **Stack**: Python · **OWASP/CWE**: CWE-20 (Improper Input Validation), CWE-915 (Mass Assignment / Improperly Controlled Modification of Object Attributes), CWE-1284 (Improper Validation of Specified Quantity in Input), OWASP A06:2025 Insecure Design / A05:2025 Injection · **Severity**: High · **Investing-relevance**: The Hono API and the Python CLI both ingest external payloads (Telegram/X/TruthSocial/Alpaca, `POST /api/geomonitor/event`); unconstrained or over-posted fields can corrupt `portfolio_state.json`, flip `is_public`, or drive resource-exhaustion against the trading host.

## Profile

### What It Is

Input validation is the discipline of deciding, at every trust boundary, exactly what shape, type, size, and range of data your code will accept — and rejecting everything else *before* it reaches business logic. It is an allowlist activity: you enumerate what is valid, not what is forbidden. In Python the standard tool is **Pydantic** (v2), which parses untrusted JSON/form data into typed models, coercing and constraining values as it goes.

**Mass assignment** (a.k.a. over-posting, auto-binding, CWE-915) is the specific failure of letting an attacker set object attributes they were never meant to control by smuggling extra keys into a request body. If a request to update a profile also accepts `is_admin` or `role` because you blindly spread the payload onto the model, the attacker just promoted themselves. The two topics live together because the cure is the same: explicitly declare the fields you accept, and ignore or reject the rest.

The mental model that matters: **parsing is not validation, and validation is not sanitization.** `json.loads` gives you a `dict`, not a guarantee. Pydantic gives you a typed, constrained object — but it does *not* escape SQL or HTML. Validation answers "is this well-formed and in-policy?"; you still parameterize queries and escape output downstream.

### Why It Matters (impact / blast radius)

Missing or weak validation is the soil every other injection grows in. An unconstrained string flows into a query, a template, a shell, a path, or a deserializer. An unbounded integer becomes an allocation that OOM-kills the worker. A nested JSON object 200 levels deep becomes a parser-stack DoS. A coerced type (`"1"` silently becoming `1`, `"on"` becoming `True`) turns a feature flag or an authorization check into a guessing game.

Mass assignment's blast radius is privilege escalation and data tampering with no exotic technique required — it is "add a field to the JSON." On a backend that holds a Supabase `service_role` key (which bypasses RLS), a single over-posted `user_id` or `is_public` field can leak or rewrite another tenant's rows. Resource-bound failures (no max length, no item caps, no range) translate directly into availability loss and cost — especially on metered edge platforms where every CPU-millisecond and byte is billed. Severity is High because these flaws are common, easy to exploit, and sit on the critical path of authorization and injection alike.

### Where It Appears (affected stacks/components)

- **Request models**: FastAPI/Pydantic, Django REST Framework serializers, Flask + Marshmallow/Pydantic — anywhere a body, query string, header, or form is bound to an object.
- **ORM update/create paths**: `Model(**request_data)`, `Model.objects.update(**data)`, SQLAlchemy `setattr` loops, `serializer.save()` with `fields = '__all__'` — the classic mass-assignment sinks.
- **File and path inputs**: filenames, archive members, `Path(user_input)` — canonicalization and traversal live here.
- **Numeric/quantity inputs**: pagination `limit`/`offset`, monetary amounts, share quantities, array sizes.
- **Config and rule parsing**: anywhere tempted to `eval()`/`exec()`/`ast.literal_eval` a user "expression," or build a regex from user input.
- **The investing project specifically**: `POST /api/geomonitor/event` and `POST /api/regenerate` payloads, scraped social/financial feeds feeding the CLI, and any write that touches `scan_runs.is_public` or `user_profiles` — these are the boundaries where strict models and field allowlists belong.

### Key References (OWASP/CWE/CVE IDs)

- **CWE-20**: Improper Input Validation (the umbrella weakness).
- **CWE-915**: Improperly Controlled Modification of Dynamically-Determined Object Attributes (mass assignment / over-posting).
- **CWE-1284**: Improper Validation of Specified Quantity in Input (missing size/range bounds).
- **CWE-502 / CWE-94**: when "parsing" via `eval`/`pickle`/`yaml.load` turns into code execution — see 22-python-deserialization.
- **OWASP A06:2025** Insecure Design (validation belongs in the design) and **A05:2025** Injection (unvalidated input is the precursor).
- Note: Pydantic validates and coerces request models but is **not** a sanitizer — it performs no SQL/HTML escaping; you must still parameterize and escape output.

## Attack Surface & Techniques

### Attack Vectors

1. **Mass assignment / over-posting**: the attacker adds keys (`is_admin`, `role`, `is_public`, `owner_id`, `balance`) to a request body that the server spreads onto a model. With `model_config = ConfigDict(extra="allow")` or `**data`, the extra fields stick.
2. **Type-coercion abuse**: lax coercion turns `"true"`/`"1"`/`"yes"` into `True`, `"007"` into `7`, or a numeric string into a number that bypasses a string allowlist. Pydantic v2's strict vs. lax mode changes the answer — know which you are in.
3. **Quantity/range abuse (CWE-1284)**: omit min/max and an attacker sends `limit=9999999`, a negative `offset`, a 50 MB string field, or a deeply nested object to exhaust memory/CPU.
4. **Canonicalization bypass**: equivalent-but-different encodings of the same value — `%2e%2e%2f`, Unicode NFC/NFKC variants, mixed case, trailing dots/whitespace — slip past a naive denylist that only checks one form.
5. **`eval`-based parsing**: `eval(user_expr)` / `exec(...)` for a "formula" or "filter" is direct RCE; even `ast.literal_eval` on huge inputs is a DoS, and a homegrown regex from user input invites ReDoS.
6. **Validation in the wrong layer**: validating in the frontend (Zod in Next.js) but trusting the body on the server, or validating after the value already hit the ORM/template/query.
7. **Schema confusion**: accepting `application/json` where you expected form data, arrays where you expected scalars, or `null`/missing where you assumed presence — each can flip a code path.

### Real-World Examples / CVEs

- **Mass assignment is a documented class, not a single CVE**: the canonical public incident is the 2012 GitHub Rails mass-assignment disclosure, where a researcher set an `update_at`/key field that should not have been bindable. The pattern recurs constantly in frameworks that auto-bind request params to models; Django REST Framework's own docs warn against `fields = '__all__'` for exactly this reason.
- **Pydantic coercion semantics**: Pydantic v2 made lax-vs-strict explicit precisely because silent coercion (`"1" -> 1`, `1 -> True` in v1-style flows) caused real logic bugs. This is a design pitfall to defend against, not a CVE.
- **`eval`-as-parser**: there is no CVE because it is documented behavior — `eval`/`exec` on untrusted input is code execution by design, the same category as `pickle` (CWE-94). Treat it identically to 22-python-deserialization.
- **Quantity bounds**: missing limits routinely show up as availability findings (CWE-1284 / CWE-400 Uncontrolled Resource Consumption) in audits; on edge/serverless they also map to denial-of-wallet.

### Threat Model (who, what, severity)

- **Who**: any client that controls a request body, query string, uploaded file, or feed payload — typically unauthenticated or low-privilege, since mass assignment is most valuable precisely when it crosses an authorization boundary.
- **What**: privilege escalation (set `role`/`is_admin`), tenant data tampering (set `owner_id`/`is_public`), resource exhaustion/cost (unbounded sizes), logic subversion via coercion, and — when validation degenerates into `eval`/`pickle`/`yaml.load` — full RCE.
- **Severity**: **High** in general; **Critical** when an over-posted field touches authorization (`role`, `is_public`, RLS-relevant ownership columns) or when "parsing" runs code. Exploitation needs no special tooling — it is editing JSON.

## Mitigations

### Primary Defenses

- [ ] **Validate at every trust boundary** with an explicit schema (Pydantic v2 model / DRF serializer with named fields), never with hand-rolled `if` checks scattered through handlers.
- [ ] **Forbid unknown fields**: set `model_config = ConfigDict(extra="forbid")` so over-posted keys are rejected, not silently kept or ignored.
- [ ] **Separate read, create, and update models**: an `*In` model lists only client-settable fields; server-owned fields (`id`, `role`, `owner_id`, `is_public`, timestamps) live only on internal/`*Out` models and are set in code.
- [ ] **Constrain sizes and ranges**: `max_length`/`min_length` on strings, `ge`/`le` on numbers, `max_length` on lists, and a hard cap on request body size and nesting depth at the gateway.
- [ ] **Prefer strict typing/coercion where ambiguity is dangerous** (auth flags, IDs, money): use `Strict*` types or `model_config = ConfigDict(strict=True)` so `"1"` is not silently a number/bool.
- [ ] **Canonicalize before you validate**: normalize Unicode (NFC), resolve paths, lowercase/trim where appropriate, then check against an allowlist — validate the canonical form you will actually use.
- [ ] **Never `eval`/`exec` untrusted input**; use a real parser, an allowlisted operator table, or `ast.literal_eval` for literals only (and bound its input size).
- [ ] **Remember Pydantic is not a sanitizer**: still parameterize SQL (see 21-python-injection) and escape HTML/templates (see 23-python-ssti-eval-cmdinjection) downstream.

### Secure Code Patterns

Mass assignment — the over-posting trap:

```python
from pydantic import BaseModel

class UserProfile(BaseModel):
    id: str
    role: str
    display_name: str

# BAD: spreading the request body onto the model lets a client send
# {"display_name": "x", "role": "admin"} and escalate privileges.
def update_profile(record: UserProfile, body: dict) -> UserProfile:
    return record.model_copy(update=body)  # over-posting -> privilege escalation
```

Use an explicit input model that forbids extras and omits server-owned fields:

```python
from pydantic import BaseModel, ConfigDict, Field

class ProfileUpdateIn(BaseModel):
    # GOOD: only client-settable fields exist here; role/id are absent and
    # cannot be set by the client. Unknown keys are rejected outright.
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=1, max_length=80)

def update_profile(record_id: str, payload: ProfileUpdateIn) -> None:
    # role/id/owner are set in code from the authenticated session, never the body.
    db.update_profile(record_id, display_name=payload.display_name)
```

DRF's equivalent footgun and its fix:

```python
# BAD: '__all__' binds every model field, including server-owned ones,
# so a client can POST is_staff/owner and over-post into them.
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = '__all__'  # mass-assignment surface
```

```python
# GOOD: enumerate client-settable fields and mark the rest read-only.
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ['display_name', 'avatar_url']      # explicit allowlist
        read_only_fields = ['id', 'owner', 'is_staff']
```

Type coercion — make ambiguity an error where it matters:

```python
from pydantic import BaseModel

# BAD: lax coercion silently turns "9999999" into an int and "yes"/"1"
# into True; a flag meant to be set only server-side can be flipped via a string.
class FlagIn(BaseModel):
    is_public: bool
    limit: int
```

```python
from pydantic import BaseModel, ConfigDict, Field

# GOOD: strict mode rejects "1"/"yes" for a bool, and bounds the quantity.
class FlagIn(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    is_public: bool
    limit: int = Field(ge=1, le=100)  # CWE-1284: bounded quantity
```

Constraining sizes and ranges (CWE-1284 / CWE-400):

```python
from pydantic import BaseModel, ConfigDict, Field

class GeoEventIn(BaseModel):
    # GOOD: every field is bounded; lists are capped; unknown keys forbidden.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    symbol: str = Field(min_length=1, max_length=12, pattern=r"^[A-Z0-9.\-]+$")
    score: float = Field(ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list, max_length=20)
```

Canonicalization before validation (path traversal + Unicode):

```python
import unicodedata
from pathlib import Path

BASE = Path("/srv/data").resolve()

# GOOD: normalize, resolve, then confirm containment in the canonical form.
def safe_path(user_name: str) -> Path:
    name = unicodedata.normalize("NFC", user_name).strip()
    candidate = (BASE / name).resolve()
    if not candidate.is_relative_to(BASE):   # Python 3.9+
        raise ValueError("path escapes the allowed directory")
    return candidate
```

`eval`-based parsing — never, and the safe alternative:

```python
# BAD: evaluating a user "formula" is remote code execution (CWE-94).
result = eval(request.args["expr"])          # e.g. expr=__import__('os').system('id')
```

```python
import ast

# GOOD: literal_eval parses ONLY Python literals (no calls, no names),
# and we bound the input size to avoid a parser-stack DoS.
def parse_literal(text: str):
    if len(text) > 10_000:
        raise ValueError("input too large")
    return ast.literal_eval(text)   # raises on anything but literals
```

### Defense in Depth

- **Body-size and depth limits at the edge**: cap request size and JSON nesting depth in the gateway/middleware (Hono/Workers, nginx, FastAPI middleware) so malformed giants never reach the parser. On Cloudflare Workers this also caps billed CPU/memory.
- **One schema per direction**: distinct request (`*In`), response (`*Out`), and persistence models prevent server-owned fields from ever being client-bindable — structurally eliminating mass assignment rather than patching it.
- **Centralize validation**: a shared validation layer (dependency-injected Pydantic models in FastAPI, a serializer base class in DRF) beats per-handler checks that drift and get skipped.
- **Pair validation with output encoding and parameterization**: validation reduces the *set* of inputs; it does not make them safe to interpolate. Keep parameterized SQL (21) and template escaping (23) regardless.
- **Defense for quantities**: combine field-level `ge/le` with rate limiting and pagination caps so even valid-but-large requests cannot be amplified (the investing POST endpoints currently have no rate limiting — see 38-rate-limiting).

### Detection & Monitoring

- **Static analysis**: `bandit` flags `eval`/`exec` (B307), and Ruff/flake8 catch obvious sinks; add custom CI greps for `fields = '__all__'`, `extra="allow"`, `model_copy(update=`, and `Model(**`.
- **Schema linting**: assert in tests that every request model sets `extra="forbid"` and that size/range constraints exist on string/numeric fields; fail CI otherwise.
- **Contract tests**: send each endpoint a payload with an extra privileged key (`role`, `is_public`, `owner_id`) and assert a 4xx — a regression test against mass assignment.
- **Runtime signals**: log and alert on validation-rejection spikes (probing), oversized-body rejections, and any 5xx from the parser (possible DoS attempt). Track 422/400 rates per endpoint.

## How to Apply

### Decision Checklist

1. **Where is the trust boundary?** Every external input (body, query, header, file, feed) gets a typed schema at the edge of your code — not deep inside a handler.
2. **Which fields may the client set?** List them explicitly on an `*In` model; everything server-owned (IDs, roles, ownership, public flags, timestamps) is absent and set in code.
3. **Are unknown fields rejected?** `extra="forbid"`. If you cannot reject, you must not spread the body onto a model.
4. **Is every value bounded?** Strings have `max_length`, numbers have `ge`/`le`, lists have `max_length`, and the gateway caps body size/depth.
5. **Is coercion safe here?** For auth flags, IDs, and money, use strict typing so `"1"` is an error, not a silent number/bool.
6. **Did you canonicalize first?** Normalize Unicode and resolve paths *before* the allowlist check, and validate the form you will actually use.
7. **Are you parsing or evaluating?** Use a real parser or `ast.literal_eval`; never `eval`/`exec`/`yaml.load`/`pickle` on untrusted input.
8. **Is downstream still protected?** Pydantic validated the shape — you still parameterize SQL and escape output.

### Common Mistakes

1. **Spreading the request body onto a model** (`Model(**data)`, `model_copy(update=body)`, `setattr` loops) — the textbook mass-assignment hole.
2. **`fields = '__all__'` in DRF** or `extra="allow"` in Pydantic — both bind fields you never meant to expose.
3. **Trusting frontend validation** (Zod in Next.js) and not re-validating on the server — the client is attacker-controlled.
4. **No size or range limits** — `limit=9999999`, megabyte strings, deeply nested JSON sail through and exhaust the worker.
5. **Relying on lax coercion** — `"yes"`/`"1"`/`"007"` silently become `True`/`1`/`7` and flip logic or bypass string allowlists.
6. **Denylist instead of allowlist** — blocking `../` misses `%2e%2e%2f` and Unicode variants; enumerate what is valid instead.
7. **Validating after the value already reached the ORM/query/template** — validation must precede use, at the boundary.
8. **Treating Pydantic as a sanitizer** — it does not escape SQL or HTML; it only constrains shape and type.
9. **`eval()`/`exec()` for a "calculator" or "filter expression"** — instant RCE; use an allowlisted operator table or `ast.literal_eval`.

### Integration with Other Topics

- **21-python-injection** — validation is the first line; parameterization is the second. Validated input is still escaped/parameterized at the sink.
- **22-python-deserialization** — `eval`/`pickle`/`yaml.load` are the worst "parsers"; treat them as code execution and never run them on untrusted data.
- **23-python-ssti-eval-cmdinjection** — pass validated data as template *variables*, never concatenate it into template source.
- **28-supabase-rls** — defense in depth for mass assignment: even if a bad field slips through, RLS on `scan_runs`/`user_profiles` should refuse the write; the `service_role` key bypasses RLS, so the app-layer allowlist is load-bearing.
- **38-rate-limiting** — pairs with quantity bounds (CWE-1284) so valid-but-large requests cannot be amplified.
- **16-nextjs-middleware-authz / 36-jwt-security** — server-owned fields (role/ownership) come from the authenticated session, never the request body.
- **53-security-testing-sast** — wire `bandit` (B307 eval, B102 exec) and grep gates for `__all__`/`extra="allow"`/`Model(**` into CI.
- **52-securing-vibecoded-checklist** — AI-generated handlers frequently spread request bodies onto models and omit `extra="forbid"`; flag these in review.

## Resources

### Essential Reading

- OWASP — Mass Assignment Cheat Sheet and Input Validation Cheat Sheet.
- Pydantic v2 docs — Models, `ConfigDict(extra=..., strict=...)`, `Field` constraints, and the conversion (lax vs. strict) tables.
- Django REST Framework docs — Serializers, `read_only_fields`, and the warning against `fields = '__all__'`.
- CWE-915 (Mass Assignment), CWE-20 (Improper Input Validation), CWE-1284 (Improper Validation of Specified Quantity).

### Online Resources

- OWASP Top 10 2025 — A06 Insecure Design and A05 Injection (https://owasp.org/Top10/2025/).
- Pydantic conversion table — strict vs. lax coercion semantics (https://docs.pydantic.dev/latest/concepts/conversion_table/).
- FastAPI docs — request models, response models, and using separate input/output schemas.
- Bandit — check B307 (`eval`) and related sink detections.

### Practice Exercises

1. Take an endpoint that does `Model(**request.json)`, send `{"role": "admin"}`, confirm escalation, then refactor to an `*In` model with `extra="forbid"` and prove the field is now rejected with a 422.
2. Write a Pydantic model in lax mode, send `"1"`/`"yes"` for an int/bool field, observe silent coercion, switch to `strict=True`, and confirm it now errors.
3. Add `ge`/`le` and `max_length` constraints to a pagination + tags model; fuzz it with `limit=-1`, `limit=10**9`, and a 10k-item list and verify each is rejected.
4. Build a path handler, bypass a naive `../` denylist with `%2e%2e%2f` and an NFKC Unicode variant, then fix it with normalize-resolve-contain and re-test.
5. Replace an `eval`-based "formula" endpoint with `ast.literal_eval` (size-bounded) or an allowlisted operator evaluator, and write a test that `__import__('os')` is refused.
