"""Plain HTTPS calls to the Claude API and the Gemini API. Keys come from the environment only."""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ModelError(Exception):
    pass


def load_env_local():
    """Read .env.local into the environment without printing anything."""
    path = ROOT / ".env.local"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _post(url, headers, body, who, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"content-type": "application/json", **headers},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read()).get("error", {}).get("message", "")
        except Exception:
            detail = ""
        if e.code in (401, 403) or "API key" in detail:
            raise ModelError(f"{who} refused the key (HTTP {e.code}). Set a working key and run again.")
        if e.code == 429:
            raise ModelError(f"{who} says the rate or spend limit is reached (HTTP 429). {detail[:200]}")
        raise ModelError(f"{who} returned HTTP {e.code}. {detail[:200]}")
    except urllib.error.URLError as e:
        raise ModelError(f"Could not reach {who}: {e.reason}")


def call_claude(prompt, system, model):
    key = os.environ.get("ANTHROPIC_API_KEY")
    data = _post("https://api.anthropic.com/v1/messages",
                 {"x-api-key": key, "anthropic-version": "2023-06-01"},
                 {"model": model, "max_tokens": 2000, "system": system,
                  "messages": [{"role": "user", "content": prompt}]}, "The Claude API")
    return "".join(b.get("text", "") for b in data.get("content", []))


def pick_gemini_model():
    """GEMINI_MODEL if set, else the first flash model the key can call."""
    if os.environ.get("GEMINI_MODEL"):
        return os.environ["GEMINI_MODEL"]
    data = _post("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                 {"x-goog-api-key": os.environ.get("GEMINI_API_KEY")}, None, "The Gemini API")
    names = [m["name"].split("/", 1)[1] for m in data.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    # Plain text flash models only, for example gemini-3.8-flash. Highest version first.
    flash = sorted((n for n in names if re.fullmatch(r"gemini-\d+(\.\d+)?-flash", n)),
                   key=lambda n: float(n.split("-")[1]), reverse=True)
    if not flash:
        raise ModelError("The Gemini API listed no flash model for this key. Set GEMINI_MODEL.")
    return flash[0]


def call_gemini(prompt, system, model):
    data = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                 {"x-goog-api-key": os.environ.get("GEMINI_API_KEY")},
                 {"systemInstruction": {"parts": [{"text": system}]},
                  "contents": [{"role": "user", "parts": [{"text": prompt}]}]}, "The Gemini API")
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise ModelError("The Gemini API returned no text: " + json.dumps(data)[:200])


def extract_code(reply):
    """The longest fenced code block, or the whole reply if there is none."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", reply, flags=re.S)
    return max(blocks, key=len) if blocks else reply
