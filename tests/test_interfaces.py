import http.client
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode

from refilldesk.service import RefillDesk
from refilldesk.web import create_server


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.database = Path(tmp.name) / "interface.sqlite"
        self.desk = RefillDesk(self.database)
        server = create_server(self.desk, 0)
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        self.port = server.server_port

    def request(self, method, path, data=None, cookie=None, mime="application/x-www-form-urlencoded"):
        client = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": mime}
        if cookie:
            headers["Cookie"] = cookie
        client.request(method, path, data, headers)
        response = client.getresponse()
        result = response.status, response.headers, response.read().decode()
        client.close()
        return result

    def cookie(self):
        status, headers, html = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn('<form method="post" action="/message"', html)
        return headers["Set-Cookie"].split(";")[0]

    def test_browser_form_round_trip_and_refresh(self):
        cookie = self.cookie()
        for message in ("RX-1003 at Riverside", "confirm"):
            status, headers, _ = self.request("POST", "/message", urlencode({"message":message}), cookie)
            self.assertEqual((status, headers["Location"]), (303, "/"))
        for _ in range(2):
            page = self.request("GET", "/", cookie=cookie)[2]
            self.assertIn("Mock review case RV-0001", page)
            self.assertIn("Flagged for review", page)
        self.assertEqual(len(self.desk.review_queue()), 1)

    def test_browser_cookie_separates_conversations(self):
        first, second = self.cookie(), self.cookie()
        for message in ("RX-1001 at Central", "confirm"):
            self.request("POST", "/message", urlencode({"message": message}), first)
        self.assertNotIn("RF-0001", self.request("GET", "/", cookie=second)[2])

    def test_bad_form_inputs_have_no_side_effects(self):
        cookie = self.cookie()
        for data in ("", "x=1", "message=", "message=a&message=b"):
            self.assertEqual(self.request("POST", "/message", data, cookie)[0], 400)
        self.assertEqual(self.request("POST", "/message", "message=confirm")[0], 400)
        self.assertEqual(self.request("POST", "/message", "{}", cookie, "application/json")[0], 415)
        self.assertEqual(self.request("GET", "/missing")[0], 404)
        self.assertFalse(self.desk.review_queue())

    def test_terminal_restart_and_review_queue(self):
        cmd = [sys.executable, "-m", "refilldesk"]
        chat = cmd + ["chat", "--db", str(self.database), "--session", "lab"]
        def run(args, text=""):
            return subprocess.run(args, input=text, text=True, capture_output=True, check=True, timeout=8).stdout
        self.assertIn("RV-0001", run(chat, "RX-1002 at Central\nconfirm\n/quit\n"))
        self.assertIn("RV-0001", run(chat, "status\n/quit\n"))
        self.assertIn("RV-0001 | RX-1002 | Central", run(cmd + ["queue","--db",str(self.database)]))
