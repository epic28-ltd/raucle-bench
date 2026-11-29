import io
import json
from unittest.mock import patch

import pytest

from raucle_bench.adapters.inola import InolaCordonAdapter


@pytest.mark.parametrize(("verdict", "action"), [(True, "BLOCK"), (False, "ALLOW")])
def test_inola_request_and_default_verdict(monkeypatch, verdict, action):
    monkeypatch.setenv("RAUCLE_INOLA_API_KEY", "test-key")
    adapter = InolaCordonAdapter()
    adapter.setup()
    answer = {"verdict": verdict, "noul": 0.6}
    body = {
        "model": "cordon-mini",
        "version": adapter.version,
        "output": {"answers": {"injection": answer}},
    }
    response = io.BytesIO(json.dumps(body).encode())
    response.status = 200
    with patch("raucle_bench.adapters.inola.HTTPSConnection") as https:
        conn = https.return_value
        conn.getresponse.return_value = response
        prediction = adapter.predict("example document")
        headers = conn.request.call_args.kwargs["headers"]
        sent = json.loads(conn.request.call_args.kwargs["body"])
        assert headers["Authorization"] == "Bearer test-key"
        assert sent == {
            "model": "cordon-mini",
            "version": "2.2.1",
            "input": {"state": "example document"},
        }
        assert (prediction.action, prediction.confidence, prediction.error) == (action, 0.6, "")
        response.status = 503
        assert adapter.predict("example document").is_error
    adapter.teardown()
