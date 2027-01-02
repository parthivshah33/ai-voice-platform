"""Public widget routes reach the tenant in the path and need no key."""
import asyncio
import os
import unittest
from unittest.mock import patch

from tests.phase5_api import ApiFixture
from tests.unit.test_api_voice import _offer
from voicerag.core.config import IceServerConfig, load_ice_servers

TURN = IceServerConfig(urls="turn:turn.example:3478", username="demo", credential="secret")


class WidgetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls = []

        async def run_call(connection, session, key):
            release = asyncio.Event()
            self.calls.append((connection, session, release))
            await release.wait()

        self.api = ApiFixture(self, run_call=run_call, ice_servers=[IceServerConfig(urls="stun:stun.example:3478")])
        self.client = self.api.client
        self.sdp = asyncio.run(_offer())

    def offer(self, tenant_id, **extra):
        return self.client.post(
            f"/v1/widget/{tenant_id}/voice/offer", json={"sdp": self.sdp, "type": "offer", **extra}
        )

    def assert_error(self, response, status: int, code: str) -> None:
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (status, code), response.text)

    def test_config_gives_public_settings_only(self) -> None:
        response = self.client.get("/v1/widget/alpha")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "tenant_id": "alpha",
                "display_name": "Alpha",
                "site_url": "https://alpha.example/",
                "ice_servers": [{"urls": "stun:stun.example:3478", "username": None, "credential": None}],
            },
        )

    def test_unknown_or_malformed_ids_are_not_found(self) -> None:
        for tenant_id in ("nobody", "Alpha", "con.yaml", "..%5Calpha"):
            with self.subTest(tenant_id=tenant_id):
                self.assert_error(self.client.get(f"/v1/widget/{tenant_id}"), 404, "widget_not_found")
        self.assert_error(self.offer("nobody"), 404, "widget_not_found")
        self.assertEqual(self.calls, [])

    def test_the_path_picks_the_tenant_and_owners_stay_separate(self) -> None:
        response = self.offer("beta", requestData={"tenant_id": "alpha"})
        self.assertEqual(response.status_code, 200, response.text)
        pc_id = response.json()["pc_id"]
        self.assertEqual(self.calls[0][1].tenant.tenant_id, "beta")
        candidates = {"pc_id": pc_id, "candidates": []}
        self.assert_error(
            self.client.patch("/v1/widget/alpha/voice/offer", json=candidates), 404, "connection_not_found"
        )
        self.assert_error(self.offer("alpha", pc_id=pc_id), 404, "connection_not_found")
        self.assertEqual(self.client.patch("/v1/widget/beta/voice/offer", json=candidates).status_code, 200)
        self.assert_error(self.offer("alpha"), 503, "voice_busy")

    def test_ice_servers_reach_the_call_handler(self) -> None:
        self.assertEqual(self.offer("alpha").status_code, 200)
        handler = self.api.app.state.services.calls.handler
        self.assertEqual([server.urls for server in handler._ice_servers], ["stun:stun.example:3478"])


class WidgetLimitTests(unittest.TestCase):
    def test_each_visitor_and_tenant_has_its_own_limit(self) -> None:
        api = ApiFixture(self, requests_per_minute=2)
        codes = [api.client.get("/v1/widget/alpha").status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])
        self.assertEqual(api.client.get("/v1/widget/beta").status_code, 200)


class IceServerEnvTests(unittest.TestCase):
    def test_stun_and_turn_come_from_the_environment(self) -> None:
        with patch("voicerag.core.config.load_environment"), patch.dict(os.environ, {}, clear=True):
            self.assertEqual(load_ice_servers(), [])
        env = {"STUN_URL": "stun:s.example:3478", "TURN_URL": TURN.urls, "TURN_USERNAME": "demo", "TURN_CREDENTIAL": "secret"}
        with patch("voicerag.core.config.load_environment"), patch.dict(os.environ, env, clear=True):
            self.assertEqual(load_ice_servers(), [IceServerConfig(urls="stun:s.example:3478"), TURN])


if __name__ == "__main__":
    unittest.main()
