"""Bedrock on the server: docker-compose passes unset AWS keys as empty strings, which must not stop the instance role being used."""
import os
import sys
import types

from backend import llm


def test_empty_aws_keys_are_treated_as_unset(monkeypatch):
    seen = {}

    class FakeClient:
        def converse(self, **kw):
            return {"output": {"message": {"content": [{"text": '{"case_type": "pension_stopped"}'}]}}}

    def client(*a, **kw):
        seen.update({k: os.environ.get(k) for k in ("AWS_BEARER_TOKEN_BEDROCK", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")})
        seen["region"] = kw.get("region_name")
        return FakeClient()

    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=client))
    for k in ("AWS_BEARER_TOKEN_BEDROCK", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "")                                # what compose gives when the key is not set
    monkeypatch.setenv("BEDROCK_MODEL_ID", "apac.amazon.nova-pro-v1:0")
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    assert "pension_stopped" in llm._call_bedrock("pension kittunnilla")
    assert seen == {"AWS_BEARER_TOKEN_BEDROCK": None, "AWS_ACCESS_KEY_ID": None, "AWS_SECRET_ACCESS_KEY": None, "region": "ap-south-1"}


def test_a_real_key_is_kept(monkeypatch):
    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("stop"))))
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "abc")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "x")
    try:
        llm._call_bedrock("hi")
    except RuntimeError:
        pass
    assert os.environ["AWS_BEARER_TOKEN_BEDROCK"] == "abc"
