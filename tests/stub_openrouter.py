"""A stand-in for OpenRouter's chat completions endpoint, for the tests: it answers with canned
replies and keeps every request it got, so a test can see exactly what left the computer.

    with StubOpenRouter() as stub:
        stub.reply(issues=[...])            # the model's answer, as OpenRouter wraps it
        stub.reply(status=402, error="...") # an error answer
        stub.reply(delay=5)                 # an answer that comes late
        ... run the script with PR_API_BASE = stub.base ...
        stub.requests[0]                    # {"path", "headers", "body"}
        stub.key_info = {...}               # what GET /key answers (the Test button), or
        stub.key_status = 401               # an error answer for it
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class StubOpenRouter:
    def __init__(self):
        self.requests: list[dict] = []
        self.replies: list[dict] = []
        self.default = {"issues": []}
        self.key_info = {"label": "sk-or-v1-012...def", "limit": None, "limit_remaining": None, "usage": 0.0}
        self.key_status = 200

    def reply(self, issues=None, status=200, error=None, delay=0.0, content=None, cost=0.0123, provider="Anthropic"):
        self.replies.append(dict(issues=issues or [], status=status, error=error, delay=delay, content=content, cost=cost,
                                 provider=provider))
        return self

    def __enter__(self):
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status, payload):
                data = json.dumps(payload).encode()
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:
                    pass  # the client gave up (a timeout case)

            def do_GET(self):
                stub.requests.append({"path": self.path, "headers": dict(self.headers), "body": None})
                if stub.key_status != 200 or "/refused/" in self.path:
                    status = stub.key_status if stub.key_status != 200 else 401
                    self.answer(status, {"error": {"code": status, "message": "No auth credentials found"}})
                else:
                    self.answer(200, {"data": stub.key_info})

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length).decode("utf-8")
                try:
                    body = json.loads(raw)
                except ValueError:
                    body = raw
                stub.requests.append({"path": self.path, "headers": dict(self.headers), "body": body})
                r = stub.replies.pop(0) if stub.replies else dict(issues=[], status=200, error=None, delay=0, content=None, cost=0.0,
                                                                   provider="Anthropic")
                if r["delay"]:
                    time.sleep(r["delay"])
                if r["status"] != 200:
                    payload = {"error": {"code": r["status"], "message": r["error"] or "error"}}
                else:
                    content = r["content"] if r["content"] is not None else json.dumps({"issues": r["issues"]})
                    payload = {"id": "gen-test", "provider": r["provider"],
                               "model": body.get("model") if isinstance(body, dict) else "",
                               "choices": [{"index": 0, "finish_reason": "stop",
                                            "message": {"role": "assistant", "content": content}}],
                               "usage": {"prompt_tokens": 3000, "completion_tokens": 200, "total_tokens": 3200,
                                         "cost": r["cost"]}}
                self.answer(r["status"], payload)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}/api/v1"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def issue(quote, fix, category="misheard_word", confidence="high", reason="A speech-recognition slip."):
    return {"quote": quote, "fix": fix, "category": category, "confidence": confidence, "reason": reason}
