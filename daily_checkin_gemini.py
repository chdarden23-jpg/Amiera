"""Dedicated Gemini transport; no shared provider or generic fallback text."""
import asyncio
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from daily_checkin_intelligence import IntelligenceUnavailable


class GeminiHTTPError(Exception):
    def __init__(self, status):
        self.status = status


def _request_json(model, key, payload):
    model = model.removeprefix("models/")
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + urllib.parse.quote(model, safe="") + ":generateContent"
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise GeminiHTTPError(exc.code) from None
    except (OSError, ValueError, TimeoutError):
        raise IntelligenceUnavailable("Gemini is temporarily unavailable.") from None


class GeminiDailyProvider:
    def __init__(self, key=None, model=None, transport=_request_json):
        self.key = key if key is not None else os.getenv("GEMINI_API_KEY")
        self.model = model if model is not None else (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite")
        self.transport = transport

    async def generate(self, instruction, context, field):
        if not self.key:
            raise IntelligenceUnavailable("Gemini is not configured.")
        payload = {
            "systemInstruction": {"parts": [{"text": instruction}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(context, ensure_ascii=False)}]}],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
                "responseSchema": {"type": "OBJECT", "properties": {field: {"type": "STRING"}},
                                   "required": [field]},
            },
        }
        try:
            try:
                response = await asyncio.to_thread(self.transport, self.model, self.key, payload)
            except GeminiHTTPError as exc:
                if exc.status != 404 or self.model.removeprefix("models/") != "gemini-3.5-flash-lite":
                    raise
                self.model = "gemini-3.1-flash-lite"
                response = await asyncio.to_thread(self.transport, self.model, self.key, payload)
            raw = response["candidates"][0]["content"]["parts"]
            result = json.loads("".join(part["text"] for part in raw))
            if not isinstance(result, dict) or not isinstance(result.get(field), str):
                raise ValueError
            return result[field]
        except (GeminiHTTPError, KeyError, IndexError, TypeError, ValueError, OSError, TimeoutError):
            raise IntelligenceUnavailable("Gemini could not generate the personalized check-in results.") from None
