"""The app's own server (server/). Run: python -m unittest discover -s tests"""
import gzip
import http.client
import io
import json
import plistlib
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
import app_server  # noqa: E402
import recalls  # noqa: E402
import setup_mac  # noqa: E402

CPSC = [
    {"RecallID": 1, "Title": "Magnetopia Recalls Magnetic Cubes", "Description": "Sets of 60 &amp; 90.", "RecallDate": "2026-11-05T00:00:00", "URL": "http://www.cpsc.gov/Recalls/2027/x y",
     "Products": [{"Name": "Magnetopia Building Cubes and Blocks", "Model": "M-60"}], "Hazards": [{"Name": "Magnets can come loose. They can be swallowed."}],
     "Remedies": [{"Name": "Consumers should stop using the cubes immediately. Call for a refund."}], "ConsumerContact": "Magnetopia at 800-555-0123 or online", "Manufacturers": [], "Importers": [{"Name": "Bébé Co"}]},
    {"RecallID": 2, "Title": "Graco Recalls Cups", "Description": "", "RecallDate": "2020-01-02T00:00:00", "URL": "https://evil.example/cpsc.gov", "Products": [], "Hazards": [], "Remedies": [], "ConsumerContact": None, "Manufacturers": None, "Importers": []},
]
SEATS = [
    {"nhtsa_id": "26C003000", "manufacturer": "Graco Children's Products, Inc.", "subject": "Child Seat May Detach from Base/FMVSS 213", "report_received_date": "2026-04-03T00:00:00.000", "consequence_summary": "It may detach.",
     "defect_summary": "Certain SnugRide Turn & Slide seats.", "corrective_action": "Graco will replace the child seat, free of charge. Owners are advised to use the vehicle seat belt (without the base) until the replacement seat arrives. Owner notification letters were mailed May 22, 2026. Owners may contact Graco customer service at 1-800-345-4109.",
     "recall_link": {"url": "https://www.nhtsa.gov/recalls?nhtsaId=26C003000"}},
    {"nhtsa_id": "99C1", "manufacturer": "OLD SEAT CO", "subject": "BUCKLE", "consequence_summary": "THE BUCKLE MAY OPEN IN A CRASH. A CHILD COULD BE HURT.", "defect_summary": "THE SNUG RIDE BUCKLE ON THESE SEATS WAS MADE WRONG."},
]
CSV = '\ufeff"Product Safety Warning Number",Product Safety Warning Date,Product Safety Warning Title,Name of product,Description,Hazard Description,Consumer Action\n27-002,"October 1, 2026","Warns, again",Mbabyjon Crib Bumpers,"Says ""stop"", now",They can block breathing.,Stop using them immediately.\n27-003,"October 2, 2026",Other,Zibby Crib Bumpers,Soft,They can block breathing.,Stop.\n'
SEARCHES = ["Graco Snug Ride", "graco snugride", "magnetopia block", "MBABYJON bumper", "Graco Wonderseat", "Zzyqx bumpers", "bébé cubes", "car seat", "OLD seat's buckle", "Graco®"]


def fake_lists(url: str) -> str:
    if "saferproducts" in url:
        return json.dumps(CPSC if "RecallTitle" in url else CPSC[:1])
    return CSV if ".csv" in url else json.dumps(SEATS)


class Recalls(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs Node to run the Netlify version")
    def test_same_answers_as_the_netlify_version(self):
        js = f"""
        const CPSC = {json.dumps(CPSC)}, SEATS = {json.dumps(SEATS)}, CSV = {json.dumps(CSV)};
        global.fetch = async u => {{ u = String(u); return {{ ok: true, json: async () => u.includes('saferproducts') ? (u.includes('RecallTitle') ? CPSC : CPSC.slice(0, 1)) : SEATS, text: async () => CSV }}; }};
        const m = await import({json.dumps((ROOT / 'netlify/functions/recalls.mjs').as_uri())}), out = [];
        for (const q of {json.dumps(SEARCHES)}) out.push(await (await m.default(new Request('https://app.example/api/recalls?q=' + encodeURIComponent(q)))).json());
        console.log(JSON.stringify(out));"""
        theirs = json.loads(subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=True, env={"TZ": "UTC", "PATH": "/usr/local/bin:/usr/bin:/bin:" + str(Path(shutil.which("node")).parent)}).stdout)
        for q, want in zip(SEARCHES, theirs):
            self.assertEqual(recalls.look_up(q, fake_lists), want, q)

    def test_a_list_that_is_down_is_reported(self):
        for name, part in (("products", "saferproducts"), ("warnings", ".csv"), ("seats", "transportation")):
            def get(url):
                if part in url:
                    raise OSError("down")
                return fake_lists(url)
            self.assertEqual([k for k, v in recalls.look_up("graco", get)["checked"].items() if not v], [name])

    def test_nothing_to_search_for(self):
        self.assertIsNone(recalls.look_up(" ! ", fake_lists))


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app_server.Server(("127.0.0.1", 0), app_server.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        app_server.Handler.ai_limit = app_server.Limit(20, 180)
        app_server.Handler.recall_limit = app_server.Limit(20, 60)

    def ask(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, body, {k.replace("_", "-"): v for k, v in headers.items()})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r, data

    def ai(self, data, **headers):
        body = data if isinstance(data, str) else json.dumps(data)
        r, out = self.ask("POST", "/api/ai", body, **{"Host": "imac.tail1.ts.net:8443", "Origin": "https://imac.tail1.ts.net:8443", **headers})
        return r.status, json.loads(out)

    def test_serves_the_app_and_says_when_nothing_changed(self):
        r, body = self.ask("GET", "/")
        self.assertEqual((r.status, body), (200, (ROOT / "index.html").read_bytes()))
        self.assertEqual(r.getheader("Cache-Control"), "no-cache")
        self.assertEqual(self.ask("GET", "/", If_None_Match=r.getheader("ETag"))[0].status, 304)
        z, packed = self.ask("GET", "/shell.js", Accept_Encoding="gzip")
        self.assertEqual(gzip.decompress(packed), (ROOT / "shell.js").read_bytes())
        for f, kind in (("/sw.js", "javascript"), ("/manifest.webmanifest", "manifest"), ("/assets/ocr/worker.min.js", "javascript"), ("/assets/icon-180.png", "png")):
            r = self.ask("HEAD", f)[0]
            self.assertEqual(r.status, 200, f)
            self.assertIn(kind, r.getheader("Content-Type"))

    def test_serves_nothing_else(self):
        for f in ("/server/app_server.py", "/.git/config", "/README.md", "/tests/app.test.js", "/netlify/functions/ai.mjs", "/../etc/passwd", "/assets/../server/setup_mac.py",
                  "/assets/%2e%2e/%2e%2e/etc/passwd", "/scripts/weekly_email.py", "//etc/passwd", "/.gitignore"):
            self.assertEqual(self.ask("GET", f)[0].status, 404, f)

    def test_other_websites_are_refused(self):
        self.assertEqual(self.ask("GET", "/", Host="evil.example")[0].status, 403)
        good = {"messages": [{"role": "user", "content": "hi"}]}
        for h in ({"Origin": "https://evil.example"}, {"Origin": ""}, {"Host": "evil.example", "Origin": "https://evil.example"}, {"Origin": "https://imac.tail1.ts.net"}):
            self.assertEqual(self.ai(good, **h)[0], 403, h)
        self.assertEqual(self.ask("GET", "/api/recalls?q=graco", Sec_Fetch_Site="cross-site")[0].status, 403)

    def test_ai_request(self):
        photo = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "abc", "extra": 1}}
        with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "sk-ant-test"}), mock.patch.object(app_server, "ask_claude", return_value=[{"type": "text", "text": "ok"}]) as sent:
            self.assertEqual(self.ai({"model": "other", "max_tokens": 99999, "messages": [{"role": "user", "content": [photo, {"type": "text", "text": "read"}]}]}), (200, {"content": [{"type": "text", "text": "ok"}]}))
            content, tokens, key = sent.call_args[0]
            self.assertEqual((tokens, key), (2000, "sk-ant-test"))
            self.assertNotIn("extra", content[0]["source"])
            for bad in ("{", "[]", {}, {"messages": []}, {"messages": [{"role": "system", "content": "x"}]}, {"messages": [{"role": "user", "content": "x" * 6001}]},
                        {"messages": [{"role": "user", "content": [photo]}]}, {"messages": [{"role": "user", "content": [photo, photo]}]}, {"messages": ["x"]}):
                self.assertEqual(self.ai(bad)[0], 400, bad)
            sent.side_effect = urllib.error.HTTPError("u", 401, "secret detail", {}, io.BytesIO())
            with mock.patch("sys.stderr"):
                self.assertEqual(self.ai({"messages": [{"role": "user", "content": "x"}]}), (502, {"error": "AI service error"}))

    def test_no_key_and_too_many(self):
        one = {"messages": [{"role": "user", "content": "x"}]}
        with mock.patch.object(app_server, "ai_key", return_value=""):
            self.assertEqual([self.ai(one)[0] for _ in range(21)], [503] * 20 + [429])
            self.assertEqual(self.ai(one, X_Forwarded_For="100.64.0.9")[0], 503)  # another phone still can


class Setup(unittest.TestCase):
    def test_key_is_private_and_not_in_the_start_file(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(setup_mac, "SETTINGS", Path(d) / "a b/settings.json"):
            setup_mac.save_settings({"port": 8010, "anthropic_api_key": "sk-ant-x"})
            self.assertEqual(setup_mac.SETTINGS.stat().st_mode & 0o777, 0o600)
            self.assertEqual(setup_mac.read_settings()["anthropic_api_key"], "sk-ant-x")
        text = plistlib.dumps(setup_mac.plist("/usr/bin/python3")).decode()
        self.assertNotIn("sk-ant", text)
        self.assertIn("KeepAlive", text)

    def test_folders_background_programs_cannot_read(self):
        home = Path("/Users/x")
        self.assertEqual(setup_mac.blocked_folder(home / "Desktop/dad-tracker", home), "Desktop")
        self.assertEqual(setup_mac.blocked_folder(home / "Library/Mobile Documents/a/b", home), "iCloud Drive")
        self.assertEqual(setup_mac.blocked_folder(home / "dad-tracker", home), "")


if __name__ == "__main__":
    unittest.main()
