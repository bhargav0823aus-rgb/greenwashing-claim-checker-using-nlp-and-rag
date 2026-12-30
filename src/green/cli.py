import argparse
import json
import sys

from .config import companies


def main():
    p = argparse.ArgumentParser(prog="green", description="Check companies' climate claims against evidence.")
    sub = p.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="answer a question from the reports")
    ask.add_argument("question")
    ask.add_argument("--company", choices=sorted(companies()))
    chk = sub.add_parser("check", help="check one claim against regulator data")
    chk.add_argument("text")
    chk.add_argument("--company", choices=sorted(companies()), required=True)
    chk.add_argument("--year", type=int, default=2024)
    srv = sub.add_parser("serve", help="start the JSON API on this computer")
    srv.add_argument("--port", type=int, default=8000)
    sub.add_parser("evaluate", help="run every test in the README and save the results")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # report text can crash some Windows terminals
    if a.command == "evaluate":
        from .evaluate import main as run
        return run()
    from .server import App, make_server
    app = App(retriever=object() if a.command == "check" else None)
    if a.command == "serve":
        print(f"Listening on http://127.0.0.1:{a.port}")
        return make_server(app, a.port).serve_forever()
    body = {k: v for k, v in vars(a).items() if k != "command"}
    print(json.dumps(getattr(app, a.command)(body), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
