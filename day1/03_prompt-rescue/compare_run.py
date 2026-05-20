import os, sys

# ── paste your new API key here ──────────────────────────────────────────────
ANTHROPIC_API_KEY = ""
# ─────────────────────────────────────────────────────────────────────────────

if not ANTHROPIC_API_KEY and not os.environ.get("ANTHROPIC_API_KEY"):
    sys.exit("Set ANTHROPIC_API_KEY above or export it in your shell before running.")
if ANTHROPIC_API_KEY:
    os.environ["ANTHROPIC_API_KEY"] = ANTHROPIC_API_KEY

# Load the eval harness from the main file
exec(open("Prompt_Rescue_solo.py").read())

# ── Approach A: single prompt ─────────────────────────────────────────────────
single_prompt = """
You are a support ticket processor. Output ONLY a valid JSON object — no markdown, no explanation, nothing else.

Required format:
{"priority": "P1|P2|P3|P4", "entities": {"product": "<string or null>", "version": "<string or null>", "error_codes": [], "affected_users": "<number as string or null>"}, "response": "<drafted reply>", "confidence": "high|medium|low"}

PRIORITY — classify by business impact in the ticket content, never by the customer's tone or use of caps/urgency words:
- P1: system down, data loss, security/PII exposure (even if 1 user reported it), or critical process blocked (payroll, billing, compliance)
- P2: major feature broken or severely degraded, meaningful users affected, no data loss or security risk
- P3: minor bug, intermittent issue, workaround exists, or ticket is too vague to assess severity
- P4: feature request or enhancement — assign P4 regardless of how urgently or angrily it is phrased
- For multi-issue tickets, use the highest applicable priority

ENTITIES — extract only what is explicitly stated; never guess or invent:
- product/version: extract if named; otherwise null
- error_codes: all mentioned error codes or HTTP status codes; [] if none
- affected_users: specific number if stated; null for vague language like "several" or "many"

CONFIDENCE: high if clear and unambiguous; medium if some uncertainty; low if vague or missing key details

RESPONSE:
- Professional tone always, regardless of how the customer writes
- Bugs (P1-P3): acknowledge the issue, confirm you're investigating, state next steps
- Feature requests (P4): thank them, acknowledge as a feature request, do NOT promise to fix or ship it
- Vague tickets: ask specific clarifying questions (product, version, steps to reproduce, user count)
- Multi-issue tickets: address each issue separately
"""

# ── Approach B: 3-step chain ──────────────────────────────────────────────────
step1_prompt = """
You classify support ticket priority based on business impact only — never on tone, caps, or urgency words.

Output exactly one line: P1, P2, P3, or P4 followed by a colon and one-sentence reason.

Rules:
- P1: system down, data loss, security/PII exposure, or critical process blocked (payroll, billing, compliance)
- P2: major feature broken, meaningful users affected, no data loss or security risk
- P3: minor bug, intermittent issue, workaround exists, or ticket too vague to assess
- P4: feature request or enhancement — always P4 regardless of urgency or anger in the phrasing
- Multiple issues: use the highest applicable priority
"""

step2_prompt = """
You extract structured data from a support ticket. Output ONLY a JSON object — no markdown, no explanation.

Format: {"product": "<string or null>", "version": "<string or null>", "error_codes": [], "affected_users": "<number as string or null>"}

Rules:
- Extract only what is explicitly stated — never infer or invent
- product: named product or module, otherwise null
- version: exact version number if stated, otherwise null
- error_codes: all mentioned error codes or HTTP status codes, [] if none
- affected_users: specific number if stated, null for vague language like "several" or "many"
"""

step3_prompt = """
You draft a customer support response and assemble the final JSON output.

You will receive a support ticket and the results from a classifier (priority) and entity extractor. Use all of it to produce the final output.

Output ONLY a valid JSON object:
{"priority": "<from classifier>", "entities": <from extractor>, "response": "<your drafted reply>", "confidence": "high|medium|low"}

Response rules:
- Always professional, regardless of customer tone
- Bugs (P1-P3): acknowledge the issue, confirm investigating, give next steps
- Feature requests (P4): thank them, treat as a feature request, never promise to fix or ship it
- Vague tickets: ask specific clarifying questions (product, version, steps to reproduce, user count)
- Multi-issue tickets: address each issue separately
"""

# ── Run the comparison ────────────────────────────────────────────────────────
print("=" * 60)
print("COMPARISON: Single Prompt vs 3-Step Chain")
print("=" * 60)

compare_prompts(
    single_prompt,
    [step1_prompt, step2_prompt, step3_prompt],
    label_a="Single Prompt",
    label_b="3-Step Chain",
)
