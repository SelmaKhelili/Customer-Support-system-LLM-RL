"""
Algeria Telecom 2026 — Agentic Dataset Converter
Provider: Groq only
Checkpoint recovery — safe to stop and resume anytime
"""
import json
import time
import logging
import os
import re
import random
from collections import deque
from typing import Optional
from groq import Groq, RateLimitError, APIStatusError

# ═══════════════════════════════════════════════════════════════════════════════
#  CONFIGURATION — fill in your keys
# ═══════════════════════════════════════════════════════════════════════════════

GROQ_KEYS = [
]

# Model priority — each has its own separate token quota pool
# llama-3.3-70b : 100,000 tokens/day
# llama-3.1-8b  : 131,072 tokens/day (fast, lower quality)
GROQ_MODELS = [
    "llama-3.3-70b-versatile",  # primary — best quality, 100k TPD
    "llama-3.1-70b-versatile",  # fallback — separate quota pool
    "llama-3.1-8b-instant",     # last resort — 131k TPD, fastest
    "gemma2-9b-it",             # extra fallback — Google Gemma via Groq
]

# Paths are relative to THIS script's directory — works regardless of where you run from
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE  = os.path.join(_SCRIPT_DIR, "artifacts", "processed", "data_merged.json")
OUTPUT_FILE = os.path.join(_SCRIPT_DIR, "artifacts", "processed", "agentic_data_11k.jsonl")

REQUEST_DELAY = 4   # seconds between requests

# ═══════════════════════════════════════════════════════════════════════════════
#  PROMPTS
# ═══════════════════════════════════════════════════════════════════════════════

SYSTEM_INSTRUCTION = """You are an expert data engineer for LLM Agent training data.
Convert the given Telecom Support Q&A into an Agentic ReAct trace.

TOOLS:
- query_network_status(location): Real-time 5G/6G tower health in Algeria.
- get_subscriber_profile(user_id): Plan details and data balance.
- billing_audit(user_id, month): Gold Card (Dahabia) payment history.
- reset_provisioning(user_id): Remote fiber/eSIM hardware reset.
- search_policy_rag(query): 2026 pricing, legal, and policy manuals.

LANGUAGE: The agent speaks Algerian-style — mixing Arabic, French, and English naturally in the RESPONSE.

CONTEXT: Your output will become the third turn in this conversation structure:
{
  "conversations": [
    {"from": "system", "value": "You are the Algeria Telecom 2026 AI Agent. Use THOUGHT -> ACTION -> OBSERVATION -> RESPONSE."},
    {"from": "human",  "value": "<the user question>"},
    {"from": "llm",    "value": "<YOUR OUTPUT — the full ReAct trace as a single string>"}
  ]
}

You only generate the THIRD turn. Return ONLY this JSON object, nothing else:
{"from": "llm", "value": "THOUGHT: <reasoning>\\nACTION: tool_name(param=\\"value\\")\\nOBSERVATION: {\\"key\\": \\"value\\"}\\nTHOUGHT: <reasoning>\\nRESPONSE: <multilingual answer>"}

STRICT RULES:
1. Return ONLY a valid JSON object with exactly two keys: "from" and "value".
2. "from" must always be "llm".
3. "value" is one string — use \\n between THOUGHT/ACTION/OBSERVATION/RESPONSE steps.
4. For complex problems use AT LEAST TWO ACTION + OBSERVATION pairs.
5. Each OBSERVATION must be a realistic JSON string inline (not nested).
6. No markdown fences, no extra text, no explanation outside the JSON."""

SYSTEM_PROMPT_FOR_DATASET = (
    "You are the Algeria Telecom 2026 AI Agent. "
    "Use THOUGHT -> ACTION -> OBSERVATION -> RESPONSE."
)

# ═══════════════════════════════════════════════════════════════════════════════
#  LOGGING
# ═══════════════════════════════════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
#  STATE
# ═══════════════════════════════════════════════════════════════════════════════
key_queue    = deque([k for k in GROQ_KEYS if k.strip()])
model_queue  = deque(GROQ_MODELS)
current_model = GROQ_MODELS[0]

# Per-model cooldown: {model_name: epoch_time_ready}
model_cooldown: dict[str, float] = {}

def get_key() -> str:
    key = key_queue[0]
    key_queue.rotate(-1)
    return key

def get_ready_model() -> Optional[str]:
    """Return the first model not in cooldown, or None if all are cooling."""
    now = time.time()
    for model in GROQ_MODELS:
        if now >= model_cooldown.get(model, 0):
            return model
    return None

def cooldown_model(model: str, seconds: int):
    model_cooldown[model] = time.time() + seconds
    log.warning(f"  Model {model} cooling down for {seconds}s")

def parse_retry_seconds(err_str: str) -> int:
    """Extract wait time from Groq error like 'try again in 2m30s' or 'in 47m52.8s'."""
    # Pattern: Xm Y.Zs
    match = re.search(r'in (\d+)m(\d+(?:\.\d+)?)', err_str)
    if match:
        return int(match.group(1)) * 60 + int(float(match.group(2))) + 5
    # Pattern: X.Zs (seconds only)
    match = re.search(r'in (\d+(?:\.\d+)?)s', err_str)
    if match:
        return int(float(match.group(1))) + 5
    return 90  # safe default

# ═══════════════════════════════════════════════════════════════════════════════
#  CHECKPOINT
# ═══════════════════════════════════════════════════════════════════════════════
def load_completed() -> set:
    done = set()
    if not os.path.exists(OUTPUT_FILE):
        return done
    log.info(f"Scanning {OUTPUT_FILE} for completed records...")
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                for turn in obj.get("conversations", []):
                    if turn.get("from") == "human":
                        done.add(turn["value"].strip())
                        break
            except json.JSONDecodeError:
                pass
    log.info(f"  -> {len(done)} already done.")
    return done

# ═══════════════════════════════════════════════════════════════════════════════
#  RESPONSE VALIDATION & REPAIR
# ═══════════════════════════════════════════════════════════════════════════════
def extract_llm_turn(raw: dict) -> Optional[dict]:
    """
    Accept and normalise whatever shape Groq returns.
    Returns {"from": "llm", "value": "..."} or None.
    """
    # Ideal case: correct shape already
    if "value" in raw and isinstance(raw["value"], str):
        raw["from"] = "llm"
        return raw

    # Model returned {"from": "llm", "value": {...}} with nested dict
    if "value" in raw and isinstance(raw["value"], dict):
        inner = raw["value"]
        if "value" in inner and isinstance(inner["value"], str):
            return {"from": "llm", "value": inner["value"]}

    # Model dumped the trace directly as keys: {"THOUGHT": ..., "RESPONSE": ...}
    if any(k in raw for k in ("THOUGHT", "ACTION", "RESPONSE")):
        parts = []
        for k in ("THOUGHT", "ACTION", "OBSERVATION", "RESPONSE"):
            if k in raw:
                parts.append(f"{k}: {raw[k]}")
        if parts:
            return {"from": "llm", "value": "\n".join(parts)}

    # Model wrapped it in an extra key — search for a string with THOUGHT in it
    for v in raw.values():
        if isinstance(v, str) and "THOUGHT" in v:
            return {"from": "llm", "value": v}
        if isinstance(v, dict):
            for vv in v.values():
                if isinstance(vv, str) and "THOUGHT" in vv:
                    return {"from": "llm", "value": vv}

    return None

# ═══════════════════════════════════════════════════════════════════════════════
#  SINGLE RECORD CONVERSION
# ═══════════════════════════════════════════════════════════════════════════════
def convert_one(entry: dict) -> Optional[dict]:
    instruction = entry.get("instruction", "").strip()
    output      = entry.get("output", "").strip()
    if not instruction:
        return None

    prompt = (
        f"Convert this Q&A into the Agentic ReAct format.\n\n"
        f"Original Question: {instruction}\n"
        f"Original Answer: {output}\n\n"
        f"Remember: return ONLY the JSON object for the 'llm' turn."
    )

    max_attempts = 10

    for attempt in range(1, max_attempts + 1):

        # Find a model that isn't in cooldown
        model = get_ready_model()
        if model is None:
            soonest = min(model_cooldown.values())
            wait    = max(1, soonest - time.time())
            log.warning(f"  All models cooling — sleeping {wait:.0f}s")
            time.sleep(wait)
            continue

        key    = get_key()
        client = Groq(api_key=key)

        log.info(f"  [attempt {attempt}] model={model} key=...{key[-6:]}")

        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_INSTRUCTION},
                    {"role": "user",   "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_tokens=2048,
            )

            raw_text = response.choices[0].message.content
            raw      = json.loads(raw_text)
            result   = extract_llm_turn(raw)

            if result is None:
                log.warning(f"  Could not extract llm turn from: {list(raw.keys())} — retrying")
                time.sleep(3)
                continue

            return {
                "conversations": [
                    {"from": "system", "value": SYSTEM_PROMPT_FOR_DATASET},
                    {"from": "human",  "value": instruction},
                    result,
                ]
            }

        except RateLimitError as e:
            err  = str(e)
            wait = parse_retry_seconds(err)
            log.warning(f"  [429] {model} — cooling {wait}s | {err[:120]}")
            cooldown_model(model, wait)

        except APIStatusError as e:
            if e.status_code == 429:
                wait = parse_retry_seconds(str(e))
                log.warning(f"  [429] {model} — cooling {wait}s")
                cooldown_model(model, wait)
            elif e.status_code == 400 and "decommission" in str(e).lower():
                # Model permanently removed — cool it down for the entire run
                log.error(f"  [400 Decommissioned] {e.model if hasattr(e, 'model') else model} — skipping forever")
                cooldown_model(model, 99999)
            else:
                log.error(f"  [API {e.status_code}] {str(e)[:120]}")
                time.sleep(10)

        except json.JSONDecodeError as e:
            log.warning(f"  JSON parse error: {e} — retrying in 5s")
            time.sleep(5)

        except Exception as e:
            log.error(f"  Unexpected: {str(e)[:140]}")
            time.sleep(random.uniform(3, 8))

    log.error(f"  Gave up: {instruction[:80]}...")
    return None

# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    if not key_queue:
        log.error("No Groq API keys configured. Fill in GROQ_KEYS at the top.")
        return

    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        log.error(f"Input file not found: {INPUT_FILE}")
        return

    total      = len(data)
    completed  = load_completed()
    todo       = [e for e in data if e.get("instruction", "").strip() not in completed]
    remaining  = len(todo)
    done_count = total - remaining

    log.info("=" * 60)
    log.info(f"Models    : {GROQ_MODELS}")
    log.info(f"Keys      : {len(key_queue)}")
    log.info(f"Total     : {total}")
    log.info(f"Done      : {done_count}")
    log.info(f"Remaining : {remaining}")
    log.info(f"Est. time : ~{remaining * REQUEST_DELAY / 3600:.1f}h at {REQUEST_DELAY}s/req")
    log.info(f"Input     : {INPUT_FILE}")
    log.info(f"Output    : {OUTPUT_FILE}")
    out_exists = os.path.exists(OUTPUT_FILE)
    out_size   = os.path.getsize(OUTPUT_FILE) / 1024 if out_exists else 0
    log.info(f"Out file  : {'EXISTS' if out_exists else 'WILL BE CREATED'} ({out_size:.1f} KB)")
    log.info("=" * 60)

    if remaining == 0:
        log.info("All records already processed!")
        return

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    success = 0
    failed  = 0

    with open(OUTPUT_FILE, "a", encoding="utf-8") as f_out:
        for i, entry in enumerate(todo):
            global_idx = done_count + i + 1
            log.info(f"[{global_idx}/{total}] {entry.get('instruction', '')[:70]}...")

            result = convert_one(entry)

            if result:
                f_out.write(json.dumps(result, ensure_ascii=False) + "\n")
                f_out.flush()
                success += 1
                if success <= 3:
                    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
                    log.info(f"  ✅ Written to {OUTPUT_FILE} ({size_kb:.1f} KB)")
            else:
                failed += 1

            if (i + 1) % 25 == 0:
                log.info(f"  -- {global_idx}/{total} | OK={success} | Failed={failed} --")

            time.sleep(REQUEST_DELAY)

    log.info("=" * 60)
    log.info(f"Done! {success} written | {failed} skipped")
    log.info(f"Total in file: {done_count + success}/{total}")

if __name__ == "__main__":
    main()