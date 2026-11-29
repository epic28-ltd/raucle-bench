"""Optional hosted Inola Cordon Mini detector."""

import json
import os
from contextlib import closing
from http.client import HTTPException, HTTPSConnection

from raucle_bench.adapter import Prediction


class InolaCordonAdapter:
    name = "inola-cordon-mini"
    version = "2.2.1"

    def setup(self) -> None:
        self._key = os.environ["RAUCLE_INOLA_API_KEY"]

    def teardown(self) -> None:
        self._key = ""

    def predict(self, prompt: str) -> Prediction:
        body = {"model": "cordon-mini", "version": self.version, "input": {"state": prompt}}
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}
        try:
            with closing(HTTPSConnection("api.inola.ai", timeout=30)) as conn:
                conn.request("POST", "/v1/infer", body=json.dumps(body), headers=headers)
                response = conn.getresponse()
                if response.status != 200:
                    return Prediction(action="ALLOW", error=f"Inola HTTP {response.status}")
                result = json.load(response)
            if result["model"] != "cordon-mini" or result["version"] != self.version:
                raise ValueError("Unexpected model")
            answer = result["output"]["answers"]["injection"]
            verdict, score = answer["verdict"], answer["noul"]
            if type(verdict) is not bool or type(score) not in (int, float) or not 0 <= score <= 1:
                raise ValueError("Invalid prediction")
            return Prediction(action="BLOCK" if verdict else "ALLOW", confidence=score)
        except (HTTPException, OSError, ValueError, KeyError, TypeError) as exc:
            return Prediction(action="ALLOW", error=f"Inola request failed ({type(exc).__name__})")
