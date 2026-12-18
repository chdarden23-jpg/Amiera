"""Expose the existing Freestyle provider call without sharing prompts or records."""

from pathlib import Path


def install_journal_transport(root: Path) -> None:
    path = root / "interactive_journal_engine.py"
    source = path.read_text(encoding="utf-8")
    anchors = (
        "def _gemini_reply(",
        "    key = _os.environ.get('GEMINI_API_KEY', '').strip()",
        "    history = []",
        "    # Use the official Gemini Developer API-key header",
        '    candidates = data.get(\'candidates\') or []',
    )
    try:
        start, key, history, transport, candidates = (
            source.index(anchor, source.index(anchors[0])) for anchor in anchors
        )
    except ValueError as exc:
        raise RuntimeError("Freestyle generation transport has changed; cannot share it safely") from exc
    if not start < key < history < transport < candidates:
        raise RuntimeError("Unexpected Freestyle generation transport layout")
    request = source[transport:candidates]
    replacements = (
        ("range(2)", "range(2 if retry and (not model_candidates or candidate_model == choices[0]) else 1)"),
        ("timeout=25", "timeout=timeout"),
        ("status in (429, 500, 502, 503, 504) and attempt == 0", "retry and (not model_candidates or candidate_model == choices[0]) and status in (429, 500, 502, 503, 504) and attempt == 0"),
        ("if attempt == 0:", "if retry and (not model_candidates or candidate_model == choices[0]) and attempt == 0:"),
    )
    for old, new in replacements:
        if request.count(old) != 1:
            raise RuntimeError("Freestyle provider retry or timeout contract changed")
        request = request.replace(old, new, 1)
    # Only affirmation calls opt into a same-provider model chain. Ordinary
    # journal requests keep exactly their existing model/error behavior.
    choices_before = """    choices = [model]
    if model == 'gemini-3.5-flash-lite':
        choices.append('gemini-3.1-flash-lite')
"""
    choices_after = choices_before + """    if model_candidates:
        allowed_transport_models = ('gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.8-flash')
        if any(item not in allowed_transport_models for item in model_candidates):
            raise JournalAIUnavailable('Generation model configuration is unavailable.')
        choices = list(dict.fromkeys(model_candidates))
"""
    exhausted_before = """                    _time.sleep(0.8)
                    continue
                raise JournalAIUnavailable('The journal conversation service is temporarily unavailable. Please try again.') from None
"""
    exhausted_after = """                    _time.sleep(0.8)
                    continue
                if model_candidates and status in (500, 502, 503, 504):
                    model_not_available = True
                    break
                raise JournalAIUnavailable('The journal conversation service is temporarily unavailable. Please try again.') from None
"""
    network_before = """                    _time.sleep(0.8)
                    continue
                raise JournalAIUnavailable('The journal conversation service is temporarily unavailable. Please try again.') from None
        if data is not None:
            break
"""
    network_after = """                    _time.sleep(0.8)
                    continue
                if model_candidates and isinstance(exc, (_urlerror.URLError, TimeoutError, OSError)):
                    model_not_available = True
                    break
                raise JournalAIUnavailable('The journal conversation service is temporarily unavailable. Please try again.') from None
        if data is not None:
            if model_candidates:
                _logger.warning('Gemini affirmation transport succeeded via model=%s', candidate_model)
            break
"""
    request_body_before = "        req = _urlrequest.Request(url, data=_json.dumps(payload).encode('utf-8'), headers={"
    request_body_after = """        request_payload = payload
        if model_candidates and candidate_model == 'gemini-3.8-flash':
            config = dict(payload.get('generationConfig') or {})
            config['thinkingConfig'] = {'thinkingLevel': 'low'}
            request_payload = dict(payload, generationConfig=config)
        req = _urlrequest.Request(url, data=_json.dumps(request_payload).encode('utf-8'), headers={"""
    for before, after in ((network_before,network_after),(exhausted_before,exhausted_after),(choices_before,choices_after),(request_body_before,request_body_after)):
        if request.count(before) != 1:
            raise RuntimeError("Gemini failover transport contract changed")
        request = request.replace(before, after, 1)
    shared = (
        "def _generate_journal_payload(payload, *, timeout=25, retry=True, model_candidates=None):\n"
        + source[key:history] + request + "    return data\n\n\n"
    )
    updated = (
        source[:start] + shared + source[start:key] + source[history:transport]
        + "    data = _generate_journal_payload(payload)\n" + source[candidates:]
    )
    compile(updated, str(path), "exec")
    path.write_text(updated, encoding="utf-8")
