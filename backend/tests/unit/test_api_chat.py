"""Chat streams stay inside one tenant and remember only delivered replies."""
import asyncio
import json
import unittest

from tests.phase5_api import ApiFixture, auth


def events(text: str) -> dict[str, dict]:
    parsed = {}
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        parsed[name.removeprefix("event: ")] = json.loads(data.removeprefix("data: "))
    return parsed


class ApiChatTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = ApiFixture(self)
        self.client = self.api.client

    def ask(self, tenant: str, message: str = "What do you know?", conversation_id: str | None = None):
        body = {"message": message, "conversation_id": conversation_id}
        return self.client.post("/v1/chat", json=body, headers=auth(self.api.keys[tenant]))

    def test_each_tenant_hears_only_its_own_passages(self) -> None:
        for tenant, other in (("alpha", "beta"), ("beta", "alpha")):
            response = self.ask(tenant)
            self.assertEqual(response.headers["content-type"].split(";")[0], "text/event-stream")
            reply = events(response.text)["answer"]["reply"]
            self.assertIn(f"Only {tenant} knows this.", reply)
            self.assertNotIn(other, reply)

    def test_follow_ups_use_history_and_ids_do_not_cross_tenants(self) -> None:
        first = events(self.ask("alpha").text)
        conversation_id = first["status"]["conversation_id"]
        self.assertIn("Earlier replies: 0.", first["answer"]["reply"])
        second = events(self.ask("alpha", conversation_id=conversation_id).text)
        self.assertIn("Earlier replies: 1.", second["answer"]["reply"])
        stolen = self.ask("beta", conversation_id=conversation_id)
        self.assertEqual((stolen.status_code, stolen.json()["error"]["code"]), (404, "conversation_not_found"))
        self.assertEqual(len(self.api.runtimes), 1)

    def test_a_busy_conversation_is_refused(self) -> None:
        conversation_id = events(self.ask("alpha").text)["status"]["conversation_id"]
        chats = self.api.app.state.services.chats
        chats.chats["alpha", conversation_id].busy = True
        response = self.ask("alpha", conversation_id=conversation_id)
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (409, "conversation_busy"))

    def _interrupted(self, conversation_id: str, *, client_leaves_while_answering: bool) -> None:
        """Drive the ASGI app directly so the client can disconnect."""
        body = json.dumps({"message": "again", "conversation_id": conversation_id}).encode()
        scope = {
            "type": "http",
            "http_version": "1.1",
            "method": "POST",
            "path": "/v1/chat",
            "raw_path": b"/v1/chat",
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "client": ("127.0.0.1", 1),
            "server": ("127.0.0.1", 8000),
            "headers": [
                (b"authorization", f"Bearer {self.api.keys['alpha']}".encode()),
                (b"content-type", b"application/json"),
            ],
            "asgi": {"version": "3.0", "spec_version": "2.3" if client_leaves_while_answering else "2.4"},
        }
        runtime = self.api.runtimes[0]
        sent: list[bytes] = []

        async def run() -> None:
            requests = [{"type": "http.request", "body": body, "more_body": False}]
            answering = asyncio.Event()

            async def receive():
                if requests:
                    return requests.pop()
                await answering.wait()
                return {"type": "http.disconnect"}

            async def send(message):
                chunk = message.get("body", b"")
                sent.append(chunk.split(b"\n", 1)[0])
                if client_leaves_while_answering and chunk.startswith(b"event: status"):
                    answering.set()
                if not client_leaves_while_answering and chunk.startswith(b"event: answer"):
                    raise OSError("client went away")

            runtime.gate = asyncio.Event() if client_leaves_while_answering else None
            try:
                await self.api.app(scope, receive, send)
            except Exception as error:
                self.assertEqual(type(error).__name__, "ClientDisconnect")
            runtime.gate = None

        runs = runtime.runs
        self.client.portal.call(run)
        # The request really reached the model, and the client left at the intended point.
        self.assertEqual(runtime.runs, runs + 1)
        self.assertEqual(b"event: answer" in sent, not client_leaves_while_answering)

    def test_an_interrupted_reply_is_not_added_to_history(self) -> None:
        for leaves_while_answering in (True, False):
            with self.subTest(leaves_while_answering=leaves_while_answering):
                self.api.runtimes.clear()
                conversation_id = events(self.ask("alpha").text)["status"]["conversation_id"]
                self._interrupted(conversation_id, client_leaves_while_answering=leaves_while_answering)
                self.assertEqual(len(self.api.runtimes[0].history), 1)
                follow_up = events(self.ask("alpha", conversation_id=conversation_id).text)
                self.assertIn("Earlier replies: 1.", follow_up["answer"]["reply"])


class ChatLimitTests(unittest.TestCase):
    def test_the_conversation_limit_and_idle_eviction(self) -> None:
        api = ApiFixture(self, max_conversations=1)
        headers = auth(api.keys["alpha"])
        self.assertEqual(api.client.post("/v1/chat", json={"message": "one"}, headers=headers).status_code, 200)
        full = api.client.post("/v1/chat", json={"message": "two"}, headers=headers)
        self.assertEqual(full.json()["error"]["code"], "conversation_limit")
        next(iter(api.app.state.services.chats.chats.values())).last_used -= 1000
        self.assertEqual(api.client.post("/v1/chat", json={"message": "two"}, headers=headers).status_code, 200)
        self.assertTrue(api.runtimes[0].closed)


if __name__ == "__main__":
    unittest.main()
