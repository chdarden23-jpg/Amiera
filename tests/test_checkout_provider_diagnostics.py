"""Checkout errors remain fail-closed; provider diagnostics cannot leak sensitive text."""
import ast
import logging
from pathlib import Path
from types import SimpleNamespace
import httpx
import pytest

@pytest.mark.parametrize("message,reason", [
    ("No eligible payment methods for", "no_eligible_payment_methods"),
    ("Invalid Stripe API version: synthetic", "invalid_api_version"),
    ("The requested API version synthetic is not available", "invalid_api_version"),
])
def test_checkout_logs_only_safe_provider_metadata(caplog,message,reason):
    source=Path(__file__).resolve().parents[1]/"main.py"
    tree=ast.parse(source.read_text())
    core=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_CORE" for t in node.targets))
    fn=next(node for node in ast.parse(core).body if isinstance(node,ast.FunctionDef) and node.name=="_signup_payment_request")
    request=httpx.Request("POST","https://api.stripe.com/v1/checkout/sessions")
    response=httpx.Response(403,request=request,headers={"Request-Id":"req_Abc123","Stripe-Version":"2026-12-16.endive"},json={"error":{"type":"invalid_request_error","code":"permission_denied","param":"line_items[0][price]","message":message+" NEVER_LOG_TEST_EMAIL@example.invalid","request_log_url":"https://logs.example/NEVER_LOG_TEST","unknown":"NEVER_LOG_SECRET"}})
    def fail(*args,**kwargs):
        response.raise_for_status()
    namespace={"membership":SimpleNamespace(httpx=SimpleNamespace(request=fail,HTTPError=httpx.HTTPError),_stripe_key=lambda:"NEVER_LOG_API_KEY"),"_signup_payment_mode":lambda:True}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"<checkout>", "exec"),namespace)
    with caplog.at_level(logging.WARNING),pytest.raises(RuntimeError,match="Stripe could not complete"):
        namespace["_signup_payment_request"]("POST","checkout/sessions",{"customer_email":"NEVER_LOG_TEST_EMAIL@example.invalid"})
    assert "permission_denied" in caplog.text and "status=403" in caplog.text
    assert "line_items[0][price]" in caplog.text
    assert "request_id=req_Abc123" in caplog.text and "response_version=2026-12-16.endive" in caplog.text
    assert f"reason={reason}" in caplog.text
    assert "NEVER_LOG" not in caplog.text
