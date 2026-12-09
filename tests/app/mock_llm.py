# Fake LLM endpoints for tests/app/agent_e2e.js: an Anthropic Messages API and an OpenAI-compatible API on :8799.
# Each asks for one what_if tool call, then answers with the recorded Brockton brief. The OpenAI one plants a wrong
# building count (3400 for 3482) so the test can prove the Checker catches it.
import json, http.server
ANS = json.load(open('' + __import__('os').path.join(__import__('os').path.dirname(__file__), '../../app/data/agent_runs.json') + ''))['runs'][0]
FINAL = ANS['answer'] + "\n\n```json\n" + json.dumps(ANS['claims']) + "\n```"
class H(http.server.BaseHTTPRequestHandler):
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Access-Control-Allow-Headers', '*'); self.send_header('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
    def do_OPTIONS(self): self.send_response(204); self.cors(); self.end_headers()
    def send(self, o): b = json.dumps(o).encode(); self.send_response(200); self.cors(); self.send_header('content-type', 'application/json'); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.send({"data": [{"id": "mock-model"}]})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['content-length'])))
        open('/tmp/domino_mock_llm.jsonl', 'a').write(json.dumps({"path": self.path, "hdr": {k: v for k, v in self.headers.items() if k.lower().startswith(('anthropic', 'x-api'))}, "n": len(body['messages'])}) + "\n")
        if self.path.endswith('/v1/messages'):
            done = any(m['role'] == 'user' and isinstance(m['content'], list) for m in body['messages'])
            self.send({"stop_reason": "end_turn", "content": [{"type": "text", "text": FINAL}]} if done else
                      {"stop_reason": "tool_use", "content": [{"type": "text", "text": "Walking the chain."}, {"type": "tool_use", "id": "tu1", "name": "what_if", "input": {"dam_id": "MA00786"}}]})
        else:
            done = any(m['role'] == 'tool' for m in body['messages'])
            msg = {"role": "assistant", "content": FINAL.replace('3,482', '3,482').replace('"buildings": 3482', '"buildings": 3400')} if done else \
                  {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "what_if", "arguments": "{\"dam_id\": \"MA00786\"}"}}]}
            self.send({"choices": [{"message": msg}]})
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', 8799), H).serve_forever()
