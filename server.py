#!/usr/bin/env python3
"""
Local server backed by Firebase Realtime Database (RTDB) using .env credentials.
Usage:
    python server.py
Then open:
    Gallery: http://localhost:2424
    Admin:   http://localhost:2424/admin.html
"""

import json
import os
import threading
import urllib.request
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

PORT = int(os.environ.get("PORT", "2424"))
FIREBASE_DATABASE_URL = os.environ.get("FIREBASE_DATABASE_URL", "").strip()
FIREBASE_SERVICE_ACCOUNT = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "").strip()
_KEY_TRANS = str.maketrans(".$#[]/", "______")
PROJECT_NAME = (os.environ.get("PROJECT_NAME", "").strip() or os.path.basename(BASE_DIR)).translate(_KEY_TRANS)
PROJECT_PATH = PROJECT_NAME

STATS_LOCK = threading.Lock()
GEO_CACHE = {}


def init_firebase():
    if firebase_admin._apps:
        return
    if not FIREBASE_DATABASE_URL:
        raise RuntimeError("FIREBASE_DATABASE_URL is missing in .env")
    if not FIREBASE_SERVICE_ACCOUNT:
        raise RuntimeError("FIREBASE_SERVICE_ACCOUNT is missing in .env")
    sa_info = json.loads(FIREBASE_SERVICE_ACCOUNT)
    cred = credentials.Certificate(sa_info)
    firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_DATABASE_URL})


def empty_stats():
    return {
        "totalVisits": 0,
        "uniqueVisitors": 0,
        "countryCount": 0,
        "countries": {},
        "visitors": {},
        "lastUpdated": None,
    }


def get_designs():
    data = db.reference(f"{PROJECT_PATH}/designs").get()
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        return [x for x in data.values() if isinstance(x, dict)]
    return []


def set_designs(designs):
    db.reference(f"{PROJECT_PATH}/designs").set(designs)


def get_stats():
    data = db.reference(f"{PROJECT_PATH}/stats").get()
    base = empty_stats()
    if isinstance(data, dict):
        base.update(data)
    if not isinstance(base.get("countries"), dict):
        base["countries"] = {}
    if not isinstance(base.get("visitors"), dict):
        base["visitors"] = {}
    return base


def set_stats(stats):
    db.reference(f"{PROJECT_PATH}/stats").set(stats)


def is_local_ip(ip):
    if not ip:
        return True
    return (
        ip in ("127.0.0.1", "::1", "localhost")
        or ip.startswith("10.")
        or ip.startswith("192.168.")
        or ip.startswith("172.16.")
    )


def lookup_country(ip):
    cache_key = "self" if is_local_ip(ip) else ip
    if cache_key in GEO_CACHE:
        return GEO_CACHE[cache_key]

    url = (
        "http://ip-api.com/json/?fields=status,country,countryCode"
        if cache_key == "self"
        else f"http://ip-api.com/json/{ip}?fields=status,country,countryCode"
    )
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            info = json.loads(resp.read().decode("utf-8"))
        if info.get("status") == "success" and info.get("country"):
            result = (info["country"], (info.get("countryCode") or "XX").upper())
            GEO_CACHE[cache_key] = result
            return result
    except Exception:
        pass
    return ("Unknown", "XX")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _client_ip(self):
        fwd = self.headers.get("X-Forwarded-For", "").strip()
        if fwd:
            return fwd.split(",")[0].strip()
        return self.client_address[0] if self.client_address else ""

    def _is_blocked_static(self, path):
        name = os.path.basename(path).lower()
        return (
            name == ".env"
            or name.startswith(".env.")
            or "firebase-adminsdk" in name
        )

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if self._is_blocked_static(path):
            return self._send_json(403, {"ok": False, "error": "Forbidden"})
        if path == "/api/designs":
            try:
                designs = get_designs()
                return self._send_json(200, {"ok": True, "autoSave": True, "storage": "rtdb", "designs": designs})
            except Exception as e:
                return self._send_json(500, {"ok": False, "error": str(e)})
        if path == "/api/stats":
            try:
                with STATS_LOCK:
                    stats = get_stats()
                return self._send_json(200, {"ok": True, "autoSave": True, "storage": "rtdb", "stats": stats})
            except Exception as e:
                return self._send_json(500, {"ok": False, "error": str(e)})
        return super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/api/designs":
            return self._handle_save_designs()
        if path == "/api/visit":
            return self._handle_visit()
        if path == "/api/stats/reset":
            return self._handle_reset_stats()
        return self._send_json(404, {"ok": False, "error": "Not found"})

    def _handle_save_designs(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, list):
                return self._send_json(400, {"ok": False, "error": "Expected a JSON array"})
        except (ValueError, UnicodeDecodeError) as e:
            return self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})

        try:
            set_designs(data)
        except Exception as e:
            return self._send_json(500, {"ok": False, "error": str(e)})

        return self._send_json(200, {"ok": True, "count": len(data), "storage": "rtdb"})

    def _handle_visit(self):
        visitor_id = ""
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 0:
                raw = self.rfile.read(length)
                payload = json.loads(raw.decode("utf-8"))
                if isinstance(payload, dict):
                    visitor_id = str(payload.get("visitorId") or "").strip()[:64]
        except (ValueError, UnicodeDecodeError):
            pass

        ip = self._client_ip()
        if not visitor_id:
            visitor_id = f"ip-{ip or 'anon'}"

        # Firebase RTDB keys cannot contain . $ # [ ] /
        safe_vid = visitor_id.translate(str.maketrans(".$#[]/", "______"))

        country, code = lookup_country(ip)
        safe_country = country.translate(str.maketrans(".$#[]/", "______"))
        now = datetime.now(timezone.utc).isoformat()

        try:
            with STATS_LOCK:
                stats = get_stats()
                stats["totalVisits"] = int(stats.get("totalVisits", 0)) + 1

                visitors = stats["visitors"]
                is_new_visitor = safe_vid not in visitors
                if is_new_visitor:
                    visitors[safe_vid] = {
                        "country": country,
                        "code": code,
                        "visits": 1,
                        "firstSeen": now,
                        "lastSeen": now,
                    }
                else:
                    v = visitors[safe_vid]
                    v["visits"] = int(v.get("visits", 0)) + 1
                    v["lastSeen"] = now
                    if not v.get("country") or v.get("country") == "Unknown":
                        v["country"] = country
                        v["code"] = code

                countries = stats["countries"]
                if safe_country not in countries:
                    countries[safe_country] = {"name": country, "code": code, "visits": 0, "unique": 0}
                countries[safe_country]["visits"] = int(countries[safe_country].get("visits", 0)) + 1
                if is_new_visitor:
                    countries[safe_country]["unique"] = int(countries[safe_country].get("unique", 0)) + 1

                stats["uniqueVisitors"] = len(visitors)
                stats["countryCount"] = len(countries)
                stats["lastUpdated"] = now

                set_stats(stats)
        except Exception as e:
            return self._send_json(500, {"ok": False, "error": str(e)})

        return self._send_json(200, {
            "ok": True,
            "country": country,
            "code": code,
            "totalVisits": stats["totalVisits"],
            "uniqueVisitors": stats["uniqueVisitors"],
            "countryCount": stats["countryCount"],
            "storage": "rtdb",
        })

    def _handle_reset_stats(self):
        try:
            with STATS_LOCK:
                stats = empty_stats()
                set_stats(stats)
        except Exception as e:
            return self._send_json(500, {"ok": False, "error": str(e)})
        return self._send_json(200, {"ok": True, "stats": stats, "storage": "rtdb"})


def main():
    init_firebase()
    os.chdir(BASE_DIR)
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, PORT), Handler)
    print(f"Serving {BASE_DIR}")
    print(f"  Gallery: http://localhost:{PORT}")
    print(f"  Admin:   http://localhost:{PORT}/admin.html")
    print(f"  Storage: Firebase RTDB -> /{PROJECT_PATH}/ (designs & stats)")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
