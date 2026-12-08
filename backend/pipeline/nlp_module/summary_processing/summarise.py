import json
import os
import re
from pathlib import Path

import httpx
import yaml

PROFILE = Path(__file__).with_name("summary_profile.yaml")
FILLER = "appears across chunks interview participants described mentioned"


def _host():
    h = os.environ.get("OLLAMA_HOST", "http://localhost:11434")  # use the variable name your extraction uses
    return h if h.startswith("http") else f"http://{h}"


def _ask(profile, f):
    evidence = {
        "label": f["label"],
        "fields": f["fields"],
        "n_chunks": f["n_chunks"],
        "stated_links": [l["statement"] for l in f["stated_links"]],
    }
    payload = {
        "model": profile["model"],
        "stream": False,
        "format": "json",
        "options": {"temperature": profile.get("temperature", 0)},
        "messages": [
            {"role": "system", "content": profile["system"]},
            {"role": "user", "content": json.dumps(evidence)},
        ],
    }
    r = httpx.post(f"{_host()}/api/chat", json=payload, timeout=profile.get("timeout", 120))
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"]).get("sentence", "")


def _words(t):
    return re.findall(r"[a-z]{5,}", t.lower())


def _valid(sentence, f):
    s = sentence.strip()
    if not s or len(s.split()) > 40:
        return False
    if f["label"].lower() not in s.lower():
        return False
    if set(re.findall(r"\d+", s)) - {str(f["n_chunks"])}:
        return False
    vocab = " ".join([f["label"], *f["fields"], FILLER,
                      *[l["statement"] for l in f["stated_links"]]])
    known = {w[:5] for w in _words(vocab)}
    return len([w for w in _words(s) if w[:5] not in known]) <= 1


def add_summaries(findings):
    profile = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))
    status = {"ok": 0, "rejected": 0, "error": None}
    for f in findings:
        try:
            s = _ask(profile, f)
        except Exception as e:
            status["error"] = str(e)[:200]
            break
        if _valid(s, f):
            f["summary"] = s.strip()
            status["ok"] += 1
        else:
            f["summary"] = None
            status["rejected"] += 1
    return status