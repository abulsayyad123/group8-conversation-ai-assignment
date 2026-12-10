import argparse
import sqlite3
from .domain import REASONS
from .service import RefillDesk
from .web import create_server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Group 8 mock prescription refill assistant")
    sub = parser.add_subparsers(dest="mode", required=True)
    chat = sub.add_parser("chat", help="interactive terminal conversation")
    web = sub.add_parser("web", help="local browser conversation")
    queue = sub.add_parser("queue", help="list simulated cases flagged for review")
    for entry in (chat, web, queue):
        entry.add_argument("--db", default="var/refilldesk.sqlite", help="local SQLite file")
    chat.add_argument("--session", default="practice", help="synthetic alias for resuming a conversation")
    web.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    try:
        desk = RefillDesk(args.db)
    except (OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Cannot open the local database: {exc}\nChoose a writable path with --db.\n")
    if args.mode == "queue":
        cases = desk.review_queue()
        if not cases:
            print("The mock review queue is empty.")
        for case in cases:
            print(f"{case['reference']} | {case['rx']} | {case['pickup']} | {REASONS[case['reason']]}")
        return
    if args.mode == "web":
        if not 0 <= args.port <= 65535:
            parser.error("--port must be between 0 and 65535")
        try:
            server = create_server(desk, args.port)
        except OSError as exc:
            parser.exit(1, f"Cannot start the browser server: {exc}\nTry --port 8010 or use chat mode.\n")
        with server:
            print(f"RefillDesk is ready at http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
        return
    print("RefillDesk | Group 8 | Synthetic records only")
    print("Try RX-1001 for a refill, RX-1002 for review. Type help for examples or /quit to exit.")
    print("Desk >", desk.view(args.session)["summary"])
    while True:
        try:
            message = input("You > ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message.strip() == "/quit":
            break
        try:
            print("Desk >", desk.turn(args.session, message)["reply"])
        except (ValueError, sqlite3.OperationalError) as exc:
            print("Desk >", str(exc))


if __name__ == "__main__":
    main()
