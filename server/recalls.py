"""Looks a product up on three official US lists: CPSC recalls, CPSC product safety warnings and NHTSA car seat recalls.

The same rules as netlify/functions/recalls.mjs, for the app's own server on a Mac. While both are in use,
tests/test_server.py runs them side by side and fails if their answers differ. Change one, change the other.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import ssl
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import quote, urlsplit

CPSC = "https://www.saferproducts.gov/RestWebServices/Recall?format=json&"
WARNINGS = "https://www.cpsc.gov/s3fs-public/recall-data/product_safety_warning_listing.csv"
SEATS = "https://data.transportation.gov/resource/6axg-epim.json?recall_type=Child%20Seat&$limit=5000"
SHOW = 8
WAIT = 12  # seconds for each list; the app itself gives up after 15

# Words too common to find anything by. They still count once a notice is found by a better word.
COMMON = set(
    "a an and the for of with in on by to my from baby babies infant toddler child children kid kids toy toys car seat "
    "seats crib cribs bed beds set sets pack new inc llc co company product products model black white blue pink gray "
    "grey red green".split()
)
csv.field_size_limit(10_000_000)


def _text(value) -> str:
    return "" if value is None or value is False or value == 0 else str(value)


def words_of(text) -> list[str]:
    t = unicodedata.normalize("NFD", _text(text))
    t = re.sub("[\u0300-\u036f]", "", t).lower()
    t = re.sub(r"['’]s\b|['’®™]", "", t, flags=re.ASCII)
    words = [w for w in re.split(r"[^a-z0-9]+", t) if w]
    return [re.sub(r"(?<=[^s])s$", "", w) if len(w) > 3 else w for w in words]


def hits(words: list[str], text) -> list[str]:
    """Which of the typed words a notice has. "snug ride" and "snugride" are the same."""
    found = words_of(text)
    has = set(found) | {a + b for a, b in zip(found, found[1:])}
    return [
        w for i, w in enumerate(words)
        if w in has or (i and words[i - 1] + w in has) or (i + 1 < len(words) and w + words[i + 1] in has)
    ]


def read_csv(text: str) -> list[dict]:
    # The real file starts with an invisible mark before the first quote, which csv would take as part of the name.
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"), newline="")))
    if not rows:
        return []
    head = [h.strip() for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if len(r) == len(head)]


def clean(value) -> str:
    t = re.sub(r"<[^>]*>", " ", _text(value))
    t = re.sub(r'https?:\S+(\s+lang="[^"]*">)?', " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&")
    t = re.sub(r"&(rsquo|#39|#8217);", "'", t)
    return re.sub(r"[\s\ufeff]+", " ", t).strip()


def calm(value) -> str:
    """Older car seat notices are all in capitals."""
    t = clean(value)
    if len(t) > 20 and t == t.upper():
        return re.sub(r"(^|[.!?] )[a-z]", lambda m: m.group().upper(), t.lower())
    return t


def sentences(value) -> list[str]:
    return re.split(r"(?<=[a-z0-9)][.!?]) (?=[A-Z])", calm(value))


def cut(t: str, n: int) -> str:
    return t if len(t) <= n else re.sub(r"\s+\S*$", "", t[:n]) + "…"


def official(url: str, host: str) -> str:
    try:
        x = urlsplit(url.strip())
        name = (x.hostname or "").lower()
    except ValueError:
        return ""
    if x.scheme.lower() != "https" or not (name == host or name.endswith("." + host)):
        return ""
    port = f":{x.port}" if x.port and x.port != 443 else ""
    safe = "/%:@!$&'()*+,;=-._~[]|^"
    out = f"https://{name}{port}{quote(x.path or '/', safe=safe)}"
    out += "?" + quote(x.query, safe=safe + "?{}`\\") if x.query else ""
    return out + ("#" + quote(x.fragment, safe=safe + "?{}\\") if x.fragment else "")


def phone_in(value) -> str:
    m = re.search(r"(?:1[-. ])?\(?\b[2-9]\d{2}\)?[-. ]\d{3}[-. ]\d{4}\b", clean(value), re.ASCII)
    return m.group() if m else ""


def what_to_do(value) -> str:
    """The notice's own words about what to do. What to do now comes first; lines about letters are left out."""
    skip = re.compile(r"letters?\b.*\b(mailed|sent|expected)|number for this recall|^owners may (also )?contact", re.I | re.A)
    first = re.compile(r"\b(until|stop using|do not use|not use|discontinue|immediately|advised|take .* away)\b", re.I | re.A)
    every = [s for s in sentences(value) if s and not skip.search(s)]
    now = [s for s in every if first.search(s)]
    return cut(" ".join((now + [s for s in every if s not in now])[:3]), 420)


def day(value) -> str:
    t = _text(value).strip()
    if re.match(r"\d{4}-\d\d-\d\d", t):
        return t[:10]
    for form in ("%B %d, %Y", "%b %d, %Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(t, form).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def _names(value, key="Name") -> list[str]:
    return [n for n in (clean(x.get(key)) for x in (value if isinstance(value, list) else []) if x) if n]


def from_cpsc(r: dict) -> dict:
    products = r.get("Products") or []
    hazards = _names(r.get("Hazards"))
    return {
        "list": "products", "id": f"c{r.get('RecallID')}", "name": cut((_names(products) or [clean(r.get("Title"))])[0], 140),
        "date": day(r.get("RecallDate")), "why": cut(sentences(hazards[0] if hazards else r.get("Title"))[0], 260),
        "todo": what_to_do(" ".join(_names(r.get("Remedies")))), "phone": phone_in(r.get("ConsumerContact")),
        "url": official(re.sub(r"^http:", "https:", _text(r.get("URL"))), "cpsc.gov"), "which": cut(calm(r.get("Description")), 600),
        "text": " ".join(_text(x) for x in [r.get("Title"), r.get("Description"), *_names(products), *[p.get("Model") for p in products],
                                            *_names(r.get("Manufacturers")), *_names(r.get("Importers"))]),
    }


def from_warning(r: dict) -> dict:
    return {
        "list": "warnings", "id": f"w{r.get('Product Safety Warning Number')}",
        "name": cut(clean(r.get("Name of product") or r.get("Product Safety Warning Title")), 140),
        "date": day(r.get("Product Safety Warning Date")), "why": cut(sentences(r.get("Hazard Description"))[0], 260),
        "todo": what_to_do(r.get("Consumer Action")), "phone": "",
        "url": official(clean(r.get("Original Product Safety Warning Announcement")), "cpsc.gov") or "https://www.cpsc.gov/Recalls",
        "which": cut(calm(r.get("Description")), 600),
        "text": " ".join(_text(r.get(k)) for k in ["Product Safety Warning Title", "Name of product", "Description", "Importers", "Manufacturers", "Distributors"]),
    }


def from_seat(r: dict) -> dict:
    subject = re.sub(r"/FMVSS.*$", "", calm(r.get("subject")))
    if subject and not subject.endswith("."):
        subject += "."
    maker = re.sub(r",? (Inc|LLC|Co|Ltd|Corp)\b.*$", "", clean(r.get("manufacturer")), flags=re.I | re.A)
    return {
        "list": "seats", "id": f"s{r.get('nhtsa_id')}", "name": cut(maker + " car seat", 140), "date": day(r.get("report_received_date")),
        "why": cut(subject + " " + calm(r.get("consequence_summary")), 300).strip(),
        "todo": what_to_do(r.get("corrective_action")), "phone": phone_in(r.get("corrective_action")),
        "url": official(_text((r.get("recall_link") or {}).get("url")), "nhtsa.gov") or "https://www.nhtsa.gov/recalls",
        "which": cut(calm(r.get("defect_summary")), 600),
        "text": " ".join(_text(r.get(k)) for k in ["manufacturer", "subject", "defect_summary"]),
    }


def sort_out(words: list[str], found: list[dict]) -> dict:
    key = [w for w in words if w not in COMMON] or words
    seen, scored = set(), []
    for f in found:
        if f["id"] in seen:
            continue
        seen.add(f["id"])
        got = [w for w in hits(words, f["text"]) if w in key]
        # A notice with only some of the words has to have the first one, usually the brand. "Cups" alone would bring up hundreds.
        if got and (len(got) == len(key) or key[0] in got):
            scored.append((len(got), len(hits(words, f["name"] + " " + f["why"])), f["date"], f))
    scored.sort(key=lambda s: s[:3], reverse=True)
    out = [({k: v for k, v in f.items() if k != "text"}, n) for n, _, _, f in scored]
    full, part = [f for f, n in out if n == len(key)], [f for f, n in out if n < len(key)]
    return {"matches": full[:SHOW], "near": [] if full else part[:SHOW], "more": max(0, (len(full) or len(part)) - SHOW)}


def tls() -> ssl.SSLContext:
    """Python from python.org has no certificates of its own until a second installer runs, so use the Mac's."""
    c = ssl.create_default_context()
    if not c.get_ca_certs() and os.path.exists("/etc/ssl/cert.pem"):
        c.load_verify_locations("/etc/ssl/cert.pem")
    return c


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"Accept": "*/*", "User-Agent": "Mozilla/5.0 (recall check)"})
    with urllib.request.urlopen(req, timeout=WAIT, context=tls()) as r:
        return r.read().decode("utf-8")


def _json_list(text: str) -> list:
    got = json.loads(text)
    if not isinstance(got, list):
        raise ValueError("not a list")
    return got


def _warnings(text: str) -> list[dict]:
    rows = read_csv(text)
    if not rows or not {"Name of product", "Product Safety Warning Number"} <= rows[0].keys():
        raise ValueError("not the list")
    return [from_warning(r) for r in rows]


def _seats(text: str) -> list[dict]:
    rows = _json_list(text)
    if not rows:
        raise ValueError("empty")
    return [from_seat(r) for r in rows]


def look_up(typed: str, get=fetch) -> dict | None:
    """None when there is nothing to search for. checked says which lists answered: only then is "no match" real."""
    words = list(dict.fromkeys(w for w in words_of((typed or "")[:120]) if len(w) > 1))[:8]
    words = [w for w in words if len(w) > 1]
    if not words:
        return None
    ask = ([w for w in words if w not in COMMON] or words)[:4]
    urls = [f"{CPSC}{field}={quote(w)}" for w in ask for field in ("RecallTitle", "ProductName", "RecallDescription")]
    found, checked = [], {}
    with ThreadPoolExecutor(max_workers=len(urls) + 2) as pool:
        jobs = {
            "products": [pool.submit(lambda u=u: [from_cpsc(r) for r in _json_list(get(u))]) for u in urls],
            "warnings": [pool.submit(lambda: _warnings(get(WARNINGS)))],
            "seats": [pool.submit(lambda: _seats(get(SEATS)))],
        }
        for name, parts in jobs.items():
            try:
                rows = [row for p in parts for row in p.result()]
                found += rows
                checked[name] = True
            except Exception:  # any failure means this list was not checked, and the app says so
                checked[name] = False
    return {**sort_out(words, found), "checked": checked}
