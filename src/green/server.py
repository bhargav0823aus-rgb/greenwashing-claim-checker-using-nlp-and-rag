"""A small JSON API that runs on this computer only.

GET  /health
POST /ask    {"question": "...", "company": "AGL"}
POST /check  {"text": "...", "company": "AGL", "year": 2024}
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .answer import answer
from .claims import parse
from .config import companies
from .regulator import Regulator
from .reports import passages, read_reports
from .retrieval import Retriever
from .verify import check

MAX_BODY = 20_000


class App:
    def __init__(self, retriever=None, regulator=None, known=None):
        self.known = known or companies()
        self.regulator = regulator or Regulator()
        self.retriever = retriever or Retriever(passages(read_reports()))

    def ask(self, body):
        question, company = body.get("question"), body.get("company")
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be some text")
        if company is not None and company not in self.known:
            raise ValueError(f"company must be one of {sorted(self.known)}")
        return answer(self.retriever, question, company)

    def check(self, body):
        text, company, year = body.get("text"), body.get("company"), body.get("year")
        if not isinstance(text, str) or company not in self.known or not isinstance(year, int):
            raise ValueError(f"needs text, year as a number, and company as one of {sorted(self.known)}")
        info = self.known[company]
        found = parse(text, year, info.get("segments", ()))
        return {"checks": [{"claim": vars(c), "verdict": check(c, self.regulator, info["regulator_name"]).as_dict()}
                           for c in found]}


def make_server(app, port=8000):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.reply(*((200, {"status": "ok"}) if self.path == "/health" else (404, {"error": "not found"})))

        def do_POST(self):
            action = {"/ask": app.ask, "/check": app.check}.get(self.path)
            if not action:
                return self.reply(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length > MAX_BODY:
                    return self.reply(413, {"error": "request too large"})
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("body must be a JSON object")
                self.reply(200, action(body))
            except ValueError as e:
                self.reply(400, {"error": str(e)})

        def log_message(self, *_):
            pass  # questions may be sensitive, so requests are not logged

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
