"""Real SDP negotiation on loopback. The call pipeline itself is replaced."""
import asyncio
import unittest

from aiortc import RTCConfiguration, RTCPeerConnection

from tests.phase5_api import ApiFixture, auth


async def _offer() -> str:
    peer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
    peer.addTransceiver("audio")
    peer.addTransceiver("video")
    peer.createDataChannel("chat")
    await peer.setLocalDescription(await peer.createOffer())
    sdp = peer.localDescription.sdp
    await peer.close()
    return sdp


class ApiVoiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls = []

        async def run_call(connection, session, key):
            release = asyncio.Event()
            self.calls.append((connection, session, key, release))
            await release.wait()

        self.api = ApiFixture(self, run_call=run_call)
        self.client = self.api.client
        self.alpha, self.beta = auth(self.api.keys["alpha"]), auth(self.api.keys["beta"])
        self.sdp = asyncio.run(_offer())

    def offer(self, headers, **extra):
        body = {"sdp": self.sdp, "type": "offer", **extra}
        return self.client.post("/v1/voice/offer", json=body, headers=headers)

    def assert_error(self, response, status: int, code: str) -> None:
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (status, code), response.text)

    def test_an_offer_gets_an_answer_and_starts_a_call_for_that_tenant(self) -> None:
        response = self.offer(self.alpha, requestData={"tenant_id": "beta"})
        self.assertEqual(response.status_code, 200, response.text)
        answer = response.json()
        self.assertEqual(answer["type"], "answer")
        self.assertIn("m=audio", answer["sdp"])
        self.assertTrue(answer["pc_id"])
        connection, session, key, _ = self.calls[0]
        self.assertEqual((connection.pc_id, session.tenant.tenant_id), (answer["pc_id"], "alpha"))
        self.assertEqual(key, "test-speech-key")

    def test_only_the_owner_can_use_a_connection(self) -> None:
        pc_id = self.offer(self.alpha).json()["pc_id"]
        candidates = {"pc_id": pc_id, "candidates": []}
        stolen = self.client.patch("/v1/voice/offer", json=candidates, headers=self.beta)
        self.assert_error(stolen, 404, "connection_not_found")
        self.assert_error(self.offer(self.beta, pc_id=pc_id), 404, "connection_not_found")
        self.assert_error(self.offer(self.alpha, pc_id="unknown"), 404, "connection_not_found")
        own = self.client.patch("/v1/voice/offer", json=candidates, headers=self.alpha)
        self.assertEqual((own.status_code, own.json()), (200, {"status": "success"}))
        bad = {"pc_id": pc_id, "candidates": [{"candidate": "x", "sdp_mid": "0", "sdp_mline_index": 0}]}
        self.assert_error(
            self.client.patch("/v1/voice/offer", json=bad, headers=self.alpha), 422, "invalid_candidate"
        )

    def test_the_call_limit_frees_up_when_a_call_ends(self) -> None:
        pc_id = self.offer(self.alpha).json()["pc_id"]
        self.assert_error(self.offer(self.beta), 503, "voice_busy")
        calls = self.api.app.state.services.calls

        async def hang_up() -> None:
            self.calls[0][3].set()
            await asyncio.wait(list(calls.tasks))

        self.client.portal.call(hang_up)
        self.assertEqual(calls.owners, {})
        self.assert_error(self.offer(self.alpha, pc_id=pc_id), 404, "connection_not_found")
        self.assertEqual(self.offer(self.beta).status_code, 200)

    def test_a_bad_offer_is_refused_without_holding_a_line(self) -> None:
        good = self.sdp
        for sdp, code in (("not sdp", "invalid_request"), ("v=0\r\nm=audio broken\r\n", "invalid_offer")):
            self.sdp = sdp
            self.assert_error(self.offer(self.alpha), 422, code)
        self.assertEqual(self.calls, [])
        self.sdp = good
        self.assertEqual(self.offer(self.alpha).status_code, 200)


class VoiceUnavailableTests(unittest.TestCase):
    def test_a_missing_speech_key_is_reported(self) -> None:
        api = ApiFixture(self, speech_key="")
        body = {"sdp": "v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n", "type": "offer"}
        response = api.client.post("/v1/voice/offer", json=body, headers=auth(api.keys["alpha"]))
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (503, "voice_unavailable"))


if __name__ == "__main__":
    unittest.main()
