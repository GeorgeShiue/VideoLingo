# Fork-only module (not in upstream VideoLingo). ask_gpt.py calls it at three points; see docs/fork/README.md.
"""Hybrid thinking, sampling temperature and per-attempt logging for `ask_gpt`.

Kept apart from ask_gpt.py so the upstream file changes by only a few lines:
- `log_attempt` decorates `ask_gpt` and writes one row per attempt to output/log/llm_calls.jsonl.
- `extra_params` returns the `reasoning_effort` and `temperature` to add to the request.
- `create` sends the request, retries once without `reasoning_effort` if the server refuses it,
  and records timing, token counts and reasoning length for the current attempt.
"""
import os
import re
import json
import time
import inspect
import functools
import threading
from datetime import datetime, timezone
from openai import BadRequestError
from rich import print as rprint
from core.utils.config_utils import load_key_or

# Steps that judge language quality; every other step only reshapes text into a fixed JSON layout.
TRANSLATE_TITLES = {"translate_faithfulness", "translate_expressiveness"}
CALL_LOG_FILE = 'output/log/llm_calls.jsonl'

_LOCK = threading.Lock()
_REASONING_REJECTED = set()  # models whose server refused `reasoning_effort` once
_current = threading.local()  # the log row of the attempt running on this thread


def _log_call(row):
    """One JSON line per attempt (failures and cache hits included) for timing analysis."""
    try:
        with _LOCK:
            os.makedirs(os.path.dirname(CALL_LOG_FILE), exist_ok=True)
            with open(CALL_LOG_FILE, 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass  # logging must never break a translation run


def _reasoning_chars(message):
    extra = getattr(message, "model_extra", None) or {}
    text = (getattr(message, "reasoning", None) or getattr(message, "reasoning_content", None)
            or extra.get("reasoning") or extra.get("reasoning_content") or "")
    return len(text)


def log_attempt(func):
    """Log every call of `func`; put it under @except_handler so each retry is its own row.

    A call that never reaches `create` (a cache hit, or an error before the request) is still logged.
    """
    signature = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "log_title": bound.arguments.get("log_title"), "model": load_key_or("api.model", None),
               "elapsed_s": None, "prompt_tokens": None, "completion_tokens": None, "reasoning_chars": 0,
               "ok": False, "error": None, "cache_hit": True,
               "reasoning_effort_sent": None, "temperature_sent": None}
        _current.row = row
        t0 = time.time()
        try:
            result = func(*args, **kwargs)
        except Exception as e:
            row["cache_hit"] = False
            if row["elapsed_s"] is None:
                row["elapsed_s"] = round(time.time() - t0, 3)
            row["error"] = f"{type(e).__name__}: {str(e)[:300]}"
            _log_call(row)
            raise
        finally:
            _current.row = None
        if row["cache_hit"]:
            row["elapsed_s"] = 0.0
        row["ok"] = True
        _log_call(row)
        return result

    return wrapper


def extra_params(log_title, is_local):
    """Request parameters to add for this step: `reasoning_effort` and `temperature`.

    Only local endpoints (Ollama and the like) get `reasoning_effort`. Translation steps keep the
    model's thinking by default; every other step turns it off. `exp.reasoning_effort_translate`,
    `exp.reasoning_effort_other` and `exp.temperature` in config.yaml override this ("" = send nothing).
    """
    params = {}
    model = load_key_or("api.model", None)
    if is_local and model not in _REASONING_REJECTED:
        if log_title in TRANSLATE_TITLES:
            effort = load_key_or("exp.reasoning_effort_translate", "")
        else:
            effort = load_key_or("exp.reasoning_effort_other", "none")
        effort = str(effort or "").strip()
        if effort:
            params["reasoning_effort"] = effort
    temperature = load_key_or("exp.temperature", "")
    if temperature not in ("", None):
        params["temperature"] = float(temperature)
    return params


def create(client, params):
    """`client.chat.completions.create(**params)`, plus the fallback and logging described above."""
    row = getattr(_current, "row", None) or {}
    row["cache_hit"] = False
    row["reasoning_effort_sent"] = params.get("reasoning_effort")
    row["temperature_sent"] = params.get("temperature")
    t0 = time.time()
    try:
        resp_raw = client.chat.completions.create(**params)
    except BadRequestError as e:
        if "reasoning_effort" not in params or not re.search(r'reason|think', str(e), re.I):
            row["elapsed_s"] = round(time.time() - t0, 3)
            raise
        # this server does not take the parameter: remember that and ask again without it
        model = params.get("model")
        _REASONING_REJECTED.add(model)
        params = {k: v for k, v in params.items() if k != "reasoning_effort"}
        row["reasoning_effort_sent"] = None
        rprint(f"[yellow]⚠️ {model} rejected reasoning_effort, sending requests without it[/yellow]")
        resp_raw = client.chat.completions.create(**params)
    except Exception:
        row["elapsed_s"] = round(time.time() - t0, 3)
        raise
    row["elapsed_s"] = round(time.time() - t0, 3)
    usage = getattr(resp_raw, "usage", None)
    row["prompt_tokens"] = getattr(usage, "prompt_tokens", None)
    row["completion_tokens"] = getattr(usage, "completion_tokens", None)
    row["reasoning_chars"] = _reasoning_chars(resp_raw.choices[0].message)
    return resp_raw
