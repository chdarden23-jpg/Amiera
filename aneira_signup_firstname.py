"""ANEIRA first-name signup wiring for the existing FastAPI account path.

Operates on application source *before import*, preserving the current signup,
subscription, authentication, and encrypted record storage architecture.
The persisted key is per-user ('aneira_account_profile', 'first_name').
No schema alteration, database recreation, or separate identity store is used.
"""
from __future__ import annotations

import ast
import re


def patch_signup_core(source: str) -> str:
    mark = "# ANEIRA_SIGNUP_FIRST_NAME_V1"
    if mark in source:
        return source

    model = "class ANEIRARegistration(BaseModel):\n email:str=Field(default='',max_length=254)\n"
    assert source.count(model) == 1, "Registration schema changed; first-name patch refused"
    source = source.replace(
        model,
        "class ANEIRARegistration(BaseModel):\n first_name:str=Field(default='',max_length=70)\n email:str=Field(default='',max_length=254)\n",
        1,
    )

    handler = (
        " token=request.cookies.get('aneira_session')\n"
        " profile=storage.identify_profile(token)\n"
        " issued_session=False\n"
    )
    assert source.count(handler) == 1, "Signup handler changed; patch refused"
    source = source.replace(
        handler,
        " first_name=p.first_name.strip()\n"
        " if first_name and (len(first_name)>70 or any(ord(ch)<32 for ch in first_name)):\n"
        "  raise HTTPException(422,'Enter a valid first name.')\n"
        " token=request.cookies.get('aneira_session')\n"
        " profile=storage.identify_profile(token)\n"
        " if not profile and not first_name:\n"
        "  raise HTTPException(422,'First name is required.')\n"
        " issued_session=False\n",
        1,
    )

    # Store only once the actual member_id is authenticated/created.
    # Updating an existing subscriber's first name is an explicitly
    # submitted account-profile update, not a replacement of that user's diary.
    checkpoint = " try:\n  access=membership.access(member_id)\n"
    assert source.count(checkpoint) == 1, "Signup membership checkpoint changed"
    source = source.replace(
        checkpoint,
        " if first_name:\n"
        "  storage.save(member_id,'aneira_account_profile','first_name',"
        "{'first_name':first_name})\n"
        + checkpoint,
        1,
    )

    # Actual form is a Python HTML constant, not an extracted dashboard file.
    # Perform the HTML mutation after the constant has been parsed, preserving
    # the original page and payment logic.
    runtime_patch = r'''
# ANEIRA_SIGNUP_FIRST_NAME_V1
_original_aneira_signup_html = ANEIRA_REGISTRATION_HTML
_signup_anchor = '<div class="entry"><label for="email">'
if _original_aneira_signup_html.count(_signup_anchor) != 1:
    raise RuntimeError('First-name signup field anchor missing')
ANEIRA_REGISTRATION_HTML = _original_aneira_signup_html.replace(
    _signup_anchor,
    '<div class="entry"><label for="first-name">First name</label>'
    '<input id="first-name" type="text" name="first_name" required '
    'autocomplete="given-name" maxlength="70"></div>' + _signup_anchor,
    1
)
_payload_anchor = "email: get('email').value,"
if ANEIRA_REGISTRATION_HTML.count(_payload_anchor) != 1:
    raise RuntimeError('First-name signup payload anchor missing')
ANEIRA_REGISTRATION_HTML = ANEIRA_REGISTRATION_HTML.replace(
    _payload_anchor,
    "first_name: get('first-name').value.trim(),\n        " + _payload_anchor,
    1
)
assert 'id="first-name"' in ANEIRA_REGISTRATION_HTML
assert "first_name: get('first-name').value.trim()" in ANEIRA_REGISTRATION_HTML
'''
    source += "\n" + runtime_patch + "\n"
    ast.parse(source)
    return source


def verify_signup_patch(source: str) -> None:
    assert source.count("# ANEIRA_SIGNUP_FIRST_NAME_V1") == 1
    assert "'aneira_account_profile','first_name'" in source
    assert "first_name:str=Field(default='',max_length=70)" in source
    assert "id=\"first-name\"" in source
    ast.parse(source)
