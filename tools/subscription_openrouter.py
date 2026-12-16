#!/usr/bin/env python3
"""An OpenRouter stand-in answered by the Claude Code CLI on this computer, so Proofreader runs
against a real model on the owner's subscription instead of paid OpenRouter credit.

    python3 tools/subscription_openrouter.py [--port 8765]
    # then point Proofreader at it: ApiBase=http://127.0.0.1:8765/api/v1 (any key)

Each POST to /api/v1/chat/completions runs `claude -p` with the request's system prompt, user message,
model, reasoning effort and JSON schema, and answers in OpenRouter's shape (choices[0].message.content
and usage.cost 0). For synthetic reports only: what is sent goes to Anthropic under the owner's
account, outside OpenRouter's zero-data-retention routing.
"""
import argparse
import json
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELS = {"anthropic/claude-opus-5.5": "opus", "anthropic/claude-sonnet-5.5": "sonnet", "anthropic/claude-haiku-5.5": "haiku"}


def text_of(content):
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content)


def answer(body):
    messages = body["messages"]
    system = "\n".join(text_of(m["content"]) for m in messages if m["role"] == "system")
    user = "\n".join(text_of(m["content"]) for m in messages if m["role"] == "user")
    argv = ["claude", "-p", "--model", MODELS.get(body.get("model"), "opus"), "--no-session-persistence",
            "--strict-mcp-config", "--tools", "", "--system-prompt", system, "--output-format", "json"]
    effort = (body.get("reasoning") or {}).get("effort")
    if effort:
        argv += ["--effort", effort]
    schema = ((body.get("response_format") or {}).get("json_schema") or {}).get("schema")
    if schema:
        argv += ["--json-schema", json.dumps(schema)]
    done = subprocess.run(argv, input=user, capture_output=True, text=True, timeout=300, cwd="/tmp")
    result = json.loads(done.stdout)
    if result.get("is_error"):
        raise RuntimeError(str(result.get("result"))[:300])
    content = json.dumps(result["structured_output"]) if result.get("structured_output") is not None else result["result"]
    return content, result.get("total_cost_usd", 0)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        start = time.time()
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        try:
            content, cost = answer(body)
            status, reply = 200, {"id": "sub-" + str(int(start * 1000)), "model": body.get("model"),
                                  "choices": [{"index": 0, "finish_reason": "stop",
                                               "message": {"role": "assistant", "content": content}}],
                                  "usage": {"cost": 0, "subscription_equivalent_usd": cost}}
        except Exception as err:  # noqa: BLE001 - every failure becomes an OpenRouter-shaped error
            status, reply = 502, {"error": {"code": 502, "message": f"stand-in failed: {err}"}}
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        print(f"{time.strftime('%H:%M:%S')} {status} {body.get('model')} {time.time() - start:.1f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"OpenRouter stand-in on http://{args.host}:{server.server_port}/api/v1", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
