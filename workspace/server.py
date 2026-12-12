#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
Self-hosted LAN/IP & Public Tunnel Web Server cho Ứng dụng Ôn Thi K76 HNUE.
Tích hợp hệ thống Tài khoản (Đăng ký / Đăng nhập) & Bảng quản trị Admin (SQLite):
  - Mật khẩu băm PBKDF2-HMAC-SHA256 (200,000 vòng + salt ngẫu nhiên 16 byte).
  - Phiên đăng nhập bằng Cookie HttpOnly / Bearer Token có thời hạn 7 ngày.
  - Tài khoản Admin đầu tiên được khởi tạo 1 lần duy nhất trên web (hoặc qua CLI).
  - Mọi người đăng ký sau mặc định là Học viên ('user'), KHÔNG có quyền Admin.
  - Admin có toàn quyền: khóa/mở khóa tài khoản, đổi quyền, đặt lại mật khẩu, xóa user,
    bật/tắt chế độ bắt buộc đăng nhập, bật/tắt tự đăng ký, xem tiến độ & rebuild web.
  - Vẫn hỗ trợ cờ --read-only nếu muốn mở chế độ khách tĩnh hoàn toàn không cần đăng nhập.
"""

import argparse
import hashlib
import hmac
import http.cookies
import http.server
import json
import os
import re
import secrets
import shutil
import socket
import socketserver
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
OUT_HTML = ROOT_DIR / "On_Thi_K76_Triet_MaTran.html"
AUTH_DB = BASE_DIR / "_auth.db"
SESSION_TTL_SEC = 7 * 86400
DB_LOCK = threading.Lock()


# =============================================================================
# 1. CƠ SỞ DỮ LIỆU NGƯỜI DÙNG & BẢO MẬT MẬT KHẨU (SQLITE + PBKDF2)
# =============================================================================
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(AUTH_DB), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db(default_require_login: bool = True):
    with DB_LOCK:
        conn = get_db()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    progress_json TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    last_login TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            defaults = {
                "require_login": "1" if default_require_login else "0",
                "allow_register": "1",
            }
            for k, v in defaults.items():
                conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
            conn.commit()
        finally:
            conn.close()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iters = 200000
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
    return f"pbkdf2_sha256${iters}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters_s, salt_hex, dk_hex = stored.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters_s))
        return hmac.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False


def valid_username(u: str) -> str:
    u = (u or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", u):
        return ""
    return u


def get_setting(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str):
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))


def has_any_admin(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'").fetchone()
    return bool(row and row["c"] > 0)


def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    tok = secrets.token_urlsafe(32)
    now_i = int(time.time())
    conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now_i,))
    conn.execute(
        "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (tok, user_id, now_i + SESSION_TTL_SEC, time.strftime("%Y-%m-%d %H:%M:%S")),
    )
    return tok


def summarize_user_progress(raw_json: str) -> str:
    if not raw_json:
        return "Chưa đồng bộ"
    try:
        st = json.loads(raw_json)
        subjs = st.get("subjects") or {}
        t = subjs.get("triet") or {}
        m = subjs.get("matran") or {}
        t_ex = len(t.get("examHistory") or [])
        m_ex = len(m.get("examHistory") or [])
        t_fc = sum(1 for v in (t.get("fcRatings") or {}).values() if v == "easy")
        m_fc = sum(1 for v in (m.get("fcRatings") or {}).values() if v == "easy")
        return f"Triết: {t_fc} thẻ, {t_ex} đề | Ma trận: {m_fc} thẻ, {m_ex} đề"
    except Exception:
        return "Đã lưu dữ liệu"


# =============================================================================
# 2. TIỆN ÍCH MẠNG & PORT
# =============================================================================
def detect_lan_ips() -> list:
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        primary = s.getsockname()[0]
        s.close()
        if primary and not primary.startswith("127."):
            ips.append(primary)
    except Exception:
        pass

    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass

    if not ips:
        ips.append("127.0.0.1")
    return ips


def fetch_public_ip(timeout: float = 2.5) -> str:
    for url in ("https://api.ipify.org", "https://icanhazip.com"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OnThiK76-Server/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                val = resp.read().decode("utf-8", errors="ignore").strip()
                if val and len(val) <= 45:
                    return val
        except Exception:
            continue
    return ""


def find_available_port(bind_host: str, preferred_port: int, strict: bool = False) -> int:
    if strict:
        return preferred_port
    for p in range(preferred_port, preferred_port + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((bind_host, p))
                return p
            except OSError:
                continue
    return preferred_port


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


# =============================================================================
# 3. HTTP REQUEST HANDLER & AUTHENTICATED APIs
# =============================================================================
def make_handler(server_meta: dict):
    class StudyServerHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            sys.stdout.write(f"[{time.strftime('%H:%M:%S')}] {self.client_address[0]} -> {format % args}\n")
            sys.stdout.flush()

        def _send_json(self, code: int, payload: dict, extra_headers: list = None):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            if extra_headers:
                for hk, hv in extra_headers:
                    self.send_header(hk, hv)
            self.end_headers()
            self.wfile.write(raw)

        def _extract_session_token(self) -> str:
            auth = (self.headers.get("Authorization") or "").strip()
            if auth.lower().startswith("bearer "):
                return auth[7:].strip()
            raw_ck = self.headers.get("Cookie") or ""
            if raw_ck:
                ck = http.cookies.SimpleCookie()
                try:
                    ck.load(raw_ck)
                    if "k76_session" in ck:
                        return ck["k76_session"].value
                except Exception:
                    pass
            return ""

        def _get_current_user(self):
            if server_meta.get("read_only"):
                return None
            tok = self._extract_session_token()
            if not tok:
                return None
            with DB_LOCK:
                conn = get_db()
                try:
                    now_i = int(time.time())
                    row = conn.execute(
                        """
                        SELECT u.id, u.username, u.full_name, u.role, u.is_active, u.last_login
                        FROM sessions s JOIN users u ON s.user_id = u.id
                        WHERE s.token = ? AND s.expires_at >= ?
                        """,
                        (tok, now_i),
                    ).fetchone()
                    if not row or not row["is_active"]:
                        return None
                    return {
                        "id": row["id"],
                        "username": row["username"],
                        "fullName": row["full_name"],
                        "role": row["role"],
                        "lastLogin": row["last_login"],
                    }
                finally:
                    conn.close()

        def _read_body_json(self) -> dict:
            length = min(int(self.headers.get("Content-Length", "0") or "0"), 4 * 1024 * 1024)
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                val = json.loads(body.decode("utf-8") or "{}")
                return val if isinstance(val, dict) else {}
            except Exception:
                return {}

        def _cookie_header(self, token: str, clear: bool = False) -> tuple:
            if clear:
                return ("Set-Cookie", "k76_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
            return ("Set-Cookie", f"k76_session={token}; Path=/; Max-Age={SESSION_TTL_SEC}; HttpOnly; SameSite=Lax")

        def do_GET(self):
            path = self.path.split("?", 1)[0]

            if path in ("/", "/index.html", "/On_Thi_K76_Triet_MaTran.html"):
                if not OUT_HTML.exists():
                    import build_web
                    build_web.build_html(update_online=False)
                data = OUT_HTML.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store, must-revalidate")
                self.end_headers()
                self.wfile.write(data)
                return

            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            if path == "/api/server-info":
                lan_ips = detect_lan_ips()
                primary_ip = server_meta["bind_host"] if server_meta["bind_host"] not in ("0.0.0.0", "") else lan_ips[0]
                port = server_meta["port"]
                st = OUT_HTML.stat() if OUT_HTML.exists() else None
                user = self._get_current_user()
                is_admin = bool(user and user["role"] == "admin")
                if server_meta.get("read_only"):
                    auth_enabled = False
                    has_adm = False
                    req_login = False
                    allow_reg = False
                else:
                    with DB_LOCK:
                        conn = get_db()
                        try:
                            auth_enabled = True
                            has_adm = has_any_admin(conn)
                            req_login = get_setting(conn, "require_login", "1") == "1"
                            allow_reg = get_setting(conn, "allow_register", "1") == "1"
                        finally:
                            conn.close()
                self._send_json(200, {
                    "status": "online",
                    "readOnly": bool(server_meta.get("read_only")),
                    "authEnabled": auth_enabled,
                    "hasAdmin": has_adm,
                    "requireLogin": req_login,
                    "allowRegister": allow_reg,
                    "user": user,
                    "isAdmin": is_admin,
                    "lanIp": primary_ip,
                    "allIps": lan_ips if is_admin else [primary_ip],
                    "publicUrl": server_meta.get("public_url", ""),
                    "port": port,
                    "url": f"http://{primary_ip}:{port}/",
                    "htmlSize": st.st_size if st else 0,
                    "buildTime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)) if st else "",
                })
                return

            if path == "/api/auth/status":
                user = self._get_current_user()
                if server_meta.get("read_only"):
                    self._send_json(200, {"authEnabled": False, "requireLogin": False, "allowRegister": False, "hasAdmin": False, "user": None})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        self._send_json(200, {
                            "authEnabled": True,
                            "hasAdmin": has_any_admin(conn),
                            "requireLogin": get_setting(conn, "require_login", "1") == "1",
                            "allowRegister": get_setting(conn, "allow_register", "1") == "1",
                            "user": user,
                        })
                    finally:
                        conn.close()
                return

            if path == "/api/user/progress":
                user = self._get_current_user()
                if not user:
                    self._send_json(401, {"ok": False, "error": "Bạn cần đăng nhập để đồng bộ tiến độ"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        row = conn.execute("SELECT progress_json FROM users WHERE id = ?", (user["id"],)).fetchone()
                        st_obj = json.loads(row["progress_json"]) if (row and row["progress_json"]) else None
                        self._send_json(200, {"ok": True, "state": st_obj})
                    finally:
                        conn.close()
                return

            if path == "/api/admin/overview":
                user = self._get_current_user()
                if not user or user["role"] != "admin":
                    self._send_json(403, {"ok": False, "error": "Chỉ tài khoản Admin mới có quyền quản lý Server"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        rows = conn.execute(
                            "SELECT id, username, full_name, role, is_active, progress_json, created_at, last_login FROM users ORDER BY id ASC"
                        ).fetchall()
                        users_list = [{
                            "id": r["id"],
                            "username": r["username"],
                            "fullName": r["full_name"],
                            "role": r["role"],
                            "isActive": bool(r["is_active"]),
                            "progressSummary": summarize_user_progress(r["progress_json"]),
                            "createdAt": r["created_at"],
                            "lastLogin": r["last_login"] or "Chưa đăng nhập",
                        } for r in rows]
                        req_login = get_setting(conn, "require_login", "1") == "1"
                        allow_reg = get_setting(conn, "allow_register", "1") == "1"
                    finally:
                        conn.close()
                self._send_json(200, {
                    "ok": True,
                    "users": users_list,
                    "settings": {"requireLogin": req_login, "allowRegister": allow_reg},
                    "server": {
                        "lanIp": detect_lan_ips()[0],
                        "port": server_meta["port"],
                        "publicUrl": server_meta.get("public_url", ""),
                    },
                })
                return

            self._send_json(404, {"ok": False, "error": "Not found"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            if server_meta.get("read_only"):
                self._send_json(403, {"ok": False, "error": "Server đang ở chế độ Chỉ đọc (tắt đăng nhập/quản trị)"})
                return

            data = self._read_body_json()

            if path == "/api/auth/setup-admin":
                u = valid_username(data.get("username"))
                fn = str(data.get("fullName") or "").strip()[:60] or u
                pw = str(data.get("password") or "")
                if not u:
                    self._send_json(400, {"ok": False, "error": "Tên đăng nhập phải dài 3-32 ký tự (a-z, 0-9, _, ., -)"})
                    return
                if len(pw) < 6:
                    self._send_json(400, {"ok": False, "error": "Mật khẩu phải từ 6 ký tự trở lên"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        if has_any_admin(conn):
                            self._send_json(403, {"ok": False, "error": "Server đã có tài khoản Admin. Không thể khởi tạo lại!"})
                            return
                        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
                        cur = conn.execute(
                            "INSERT INTO users (username, full_name, password_hash, role, is_active, created_at, last_login) VALUES (?, ?, ?, 'admin', 1, ?, ?)",
                            (u, fn, hash_password(pw), now_s, now_s),
                        )
                        uid = cur.lastrowid
                        tok = create_session(conn, uid)
                        conn.commit()
                    except sqlite3.IntegrityError:
                        self._send_json(400, {"ok": False, "error": "Tên đăng nhập đã tồn tại"})
                        return
                    finally:
                        conn.close()
                self._send_json(200, {
                    "ok": True,
                    "token": tok,
                    "user": {"id": uid, "username": u, "fullName": fn, "role": "admin"},
                }, [self._cookie_header(tok)])
                return

            if path == "/api/auth/register":
                u = valid_username(data.get("username"))
                fn = str(data.get("fullName") or "").strip()[:60] or u
                pw = str(data.get("password") or "")
                if not u:
                    self._send_json(400, {"ok": False, "error": "Tên đăng nhập hợp lệ gồm 3-32 ký tự (a-z, 0-9, _, ., -)"})
                    return
                if len(pw) < 6:
                    self._send_json(400, {"ok": False, "error": "Mật khẩu phải tối thiểu 6 ký tự"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        if not has_any_admin(conn):
                            self._send_json(400, {"ok": False, "error": "Chủ server chưa khởi tạo tài khoản Admin đầu tiên"})
                            return
                        if get_setting(conn, "allow_register", "1") != "1":
                            self._send_json(403, {"ok": False, "error": "Quản trị viên đã tạm khóa chức năng tự đăng ký tài khoản"})
                            return
                        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
                        cur = conn.execute(
                            "INSERT INTO users (username, full_name, password_hash, role, is_active, created_at, last_login) VALUES (?, ?, ?, 'user', 1, ?, ?)",
                            (u, fn, hash_password(pw), now_s, now_s),
                        )
                        uid = cur.lastrowid
                        tok = create_session(conn, uid)
                        conn.commit()
                    except sqlite3.IntegrityError:
                        self._send_json(400, {"ok": False, "error": "Tên đăng nhập này đã có người sử dụng"})
                        return
                    finally:
                        conn.close()
                self._send_json(200, {
                    "ok": True,
                    "token": tok,
                    "user": {"id": uid, "username": u, "fullName": fn, "role": "user"},
                }, [self._cookie_header(tok)])
                return

            if path == "/api/auth/login":
                u = valid_username(data.get("username"))
                pw = str(data.get("password") or "")
                if not u or not pw:
                    self._send_json(400, {"ok": False, "error": "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        row = conn.execute(
                            "SELECT id, username, full_name, password_hash, role, is_active FROM users WHERE username = ?",
                            (u,),
                        ).fetchone()
                        if not row or not verify_password(pw, row["password_hash"]):
                            self._send_json(401, {"ok": False, "error": "Sai tên đăng nhập hoặc mật khẩu"})
                            return
                        if not row["is_active"]:
                            self._send_json(403, {"ok": False, "error": "Tài khoản của bạn đã bị Quản trị viên tạm khóa"})
                            return
                        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
                        conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_s, row["id"]))
                        tok = create_session(conn, row["id"])
                        conn.commit()
                        user_obj = {"id": row["id"], "username": row["username"], "fullName": row["full_name"], "role": row["role"]}
                    finally:
                        conn.close()
                self._send_json(200, {"ok": True, "token": tok, "user": user_obj}, [self._cookie_header(tok)])
                return

            if path == "/api/auth/logout":
                tok = self._extract_session_token()
                if tok:
                    with DB_LOCK:
                        conn = get_db()
                        try:
                            conn.execute("DELETE FROM sessions WHERE token = ?", (tok,))
                            conn.commit()
                        finally:
                            conn.close()
                self._send_json(200, {"ok": True}, [self._cookie_header("", clear=True)])
                return

            if path == "/api/user/progress":
                user = self._get_current_user()
                if not user:
                    self._send_json(401, {"ok": False, "error": "Bạn cần đăng nhập để đồng bộ tiến độ"})
                    return
                st_obj = data.get("state")
                if not isinstance(st_obj, dict):
                    self._send_json(400, {"ok": False, "error": "Dữ liệu state không hợp lệ"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        conn.execute(
                            "UPDATE users SET progress_json = ? WHERE id = ?",
                            (json.dumps(st_obj, ensure_ascii=False), user["id"]),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(200, {"ok": True, "savedAt": time.strftime("%H:%M:%S")})
                return

            if path == "/api/admin/settings":
                user = self._get_current_user()
                if not user or user["role"] != "admin":
                    self._send_json(403, {"ok": False, "error": "Chỉ Admin mới có quyền thay đổi cấu hình Server"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        if "requireLogin" in data:
                            set_setting(conn, "require_login", "1" if data["requireLogin"] else "0")
                        if "allowRegister" in data:
                            set_setting(conn, "allow_register", "1" if data["allowRegister"] else "0")
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(200, {"ok": True})
                return

            if path == "/api/admin/user-action":
                user = self._get_current_user()
                if not user or user["role"] != "admin":
                    self._send_json(403, {"ok": False, "error": "Chỉ Admin mới có quyền quản lý thành viên"})
                    return
                uid = int(data.get("userId") or 0)
                action = str(data.get("action") or "")
                if uid <= 0:
                    self._send_json(400, {"ok": False, "error": "userId không hợp lệ"})
                    return
                if uid == user["id"] and action in ("delete", "toggle_active", "set_role"):
                    self._send_json(400, {"ok": False, "error": "Không thể tự khóa, hạ quyền hoặc xóa chính tài khoản Admin đang đăng nhập"})
                    return
                with DB_LOCK:
                    conn = get_db()
                    try:
                        target = conn.execute("SELECT id, is_active, role FROM users WHERE id = ?", (uid,)).fetchone()
                        if not target:
                            self._send_json(404, {"ok": False, "error": "Không tìm thấy tài khoản"})
                            return
                        if action == "toggle_active":
                            new_val = 0 if target["is_active"] else 1
                            conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_val, uid))
                            if new_val == 0:
                                conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
                        elif action == "set_role":
                            new_role = "admin" if data.get("value") == "admin" else "user"
                            conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, uid))
                        elif action == "reset_password":
                            new_pw = str(data.get("value") or "")
                            if len(new_pw) < 6:
                                self._send_json(400, {"ok": False, "error": "Mật khẩu mới phải từ 6 ký tự"})
                                return
                            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_pw), uid))
                            conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
                        elif action == "delete":
                            conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
                            conn.execute("DELETE FROM users WHERE id = ?", (uid,))
                        else:
                            self._send_json(400, {"ok": False, "error": "Hành động không hợp lệ"})
                            return
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(200, {"ok": True})
                return

            if path == "/api/rebuild":
                user = self._get_current_user()
                if not user or user["role"] != "admin":
                    self._send_json(403, {"ok": False, "error": "Chỉ Admin mới có quyền build nâng cấp web"})
                    return
                try:
                    import build_web
                    use_online = bool(data.get("updateOnline", True))
                    out = build_web.build_html(update_online=use_online)
                    self._send_json(200, {
                        "ok": True,
                        "size": out.stat().st_size,
                        "updatedOnline": use_online,
                        "rebuiltAt": time.strftime("%H:%M:%S"),
                    })
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                return

            self._send_json(404, {"ok": False, "error": "Unknown API endpoint"})

    return StudyServerHandler


# =============================================================================
# 4. KHỞI CHẠY SERVER & ĐƯỜNG HÀM CÔNG CỘNG
# =============================================================================
def start_public_tunnel(port: int, server_meta: dict):
    """Mở đường hầm HTTPS công cộng không cần quyền Admin/Root hệ điều hành."""
    cmd = None
    if shutil.which("cloudflared"):
        cmd = ["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"]
    elif shutil.which("ssh"):
        null_hosts = "NUL" if os.name == "nt" else "/dev/null"
        cmd = [
            "ssh", "-o", "StrictHostKeyChecking=no", "-o", f"UserKnownHostsFile={null_hosts}",
            "-o", "ServerAliveInterval=30", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"
        ]
    elif shutil.which("npx"):
        cmd = ["npx", "--yes", "localtunnel", "--port", str(port)]

    if not cmd:
        print("[WARN] Không tìm thấy cloudflared / ssh / npx để mở link công cộng.")
        return None

    print(f"[NET] Đang mở đường hầm HTTPS công cộng qua {cmd[0]}... Xin chờ vài giây...")
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )

    url_re = re.compile(r"(https://(?!admin\.|api\.|www\.)[a-zA-Z0-9.-]+\.(?:trycloudflare\.com|lhr\.life|loca\.lt))")

    def reader():
        announced = False
        for line in proc.stdout:
            m = url_re.search(line)
            if m and not announced:
                announced = True
                pub_url = m.group(1)
                server_meta["public_url"] = pub_url
                print("\n" + "*" * 64)
                print("  LINK CHIA SE CONG CONG (CO XAC THUC DANG NHAP / DANG KY):")
                print(f"  >> {pub_url}")
                print("*" * 64 + "\n")
                sys.stdout.flush()

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    return proc


def run_server(bind_host: str = "0.0.0.0", port: int = 8080, strict_port: bool = False,
               do_build: bool = False, update_online: bool = False, check_public_ip: bool = False,
               read_only: bool = False, admin_token: str = "", public_tunnel: bool = False,
               require_login: bool = True, admin_user: str = "", admin_pass: str = ""):
    sys.path.insert(0, str(BASE_DIR))
    if do_build or not OUT_HTML.exists():
        import build_web
        build_web.build_html(update_online=update_online)

    if not read_only:
        init_auth_db(default_require_login=require_login)
        if admin_user and admin_pass and len(admin_pass) >= 6:
            u_clean = valid_username(admin_user)
            if u_clean:
                with DB_LOCK:
                    conn = get_db()
                    try:
                        if not has_any_admin(conn):
                            now_s = time.strftime("%Y-%m-%d %H:%M:%S")
                            conn.execute(
                                "INSERT OR IGNORE INTO users (username, full_name, password_hash, role, is_active, created_at) VALUES (?, 'Quản trị viên', ?, 'admin', 1, ?)",
                                (u_clean, hash_password(admin_pass), now_s),
                            )
                            conn.commit()
                    finally:
                        conn.close()

    actual_port = find_available_port(bind_host, port, strict=strict_port)
    lan_ips = detect_lan_ips()
    pub_ip = fetch_public_ip() if check_public_ip else ""

    meta = {
        "bind_host": bind_host,
        "port": actual_port,
        "read_only": bool(read_only),
        "public_url": "",
    }

    httpd = ThreadingHTTPServer((bind_host, actual_port), make_handler(meta))
    print("\n" + "=" * 64)
    print("  SERVER ON THI K76 HNUE DA SAN SANG")
    print("=" * 64)
    print(f"  - Dia chi tren may nay : http://127.0.0.1:{actual_port}/")
    for ip in lan_ips:
        print(f"  - Dia chi LAN / Wi-Fi  : http://{ip}:{actual_port}/")
    if pub_ip:
        print(f"  - IP Cong cong (WAN)   : http://{pub_ip}:{actual_port}/")
    if read_only:
        print("  - Che do               : CHI DOC (Khach xem tu do, tat Dang nhap & Admin)")
    else:
        with DB_LOCK:
            conn = get_db()
            try:
                has_adm = has_any_admin(conn)
            finally:
                conn.close()
        print(f"  - Che do Tai khoan     : BAT (Dang ky / Dang nhap & Quan ly Admin)")
        print(f"  - Co so du lieu Auth   : {AUTH_DB}")
        if not has_adm:
            print("  - LUU Y LAN DAU        : Hay mo web lan dau de tao tai khoan ADMIN dau tien!")
    print("  - Nhan Ctrl + C de tat server.")
    print("=" * 64 + "\n")

    tunnel_proc = start_public_tunnel(actual_port, meta) if public_tunnel else None

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[STOP] Da dung Server.")
        if tunnel_proc:
            tunnel_proc.terminate()
        httpd.server_close()


def main():
    parser = argparse.ArgumentParser(description="Tu build & chay Web Server co he thong Dang nhap/Dang ky & Quan ly Admin")
    parser.add_argument("--ip", "--host", dest="host", default="0.0.0.0", help="Dia chi IP bind (mac dinh 0.0.0.0)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")), help="Cong HTTP (mac dinh 8080)")
    parser.add_argument("--strict-port", action="store_true", help="Khong tu dong doi cong neu cong dang ban")
    parser.add_argument("--build", action="store_true", help="Build lai HTML truoc khi khoi dong server")
    parser.add_argument("--update-online", action="store_true", help="Tai/nang cap tai nguyen CDN tu mang khi build")
    parser.add_argument("--public-ip", action="store_true", help="Truy van them dia chi IP cong cong")
    parser.add_argument("--read-only", action="store_true", help="Che do Khach chi doc (tat dang nhap & quan tri)")
    parser.add_argument("--no-login-wall", action="store_true", help="Cho phep vao hoc ngay nhung van cho dang ky/dang nhap Admin")
    parser.add_argument("--admin-user", default="", help="Ten dang nhap Admin khoi tao san (tuy chon)")
    parser.add_argument("--admin-pass", default="", help="Mat khau Admin khoi tao san (>=6 ky tu, tuy chon)")
    parser.add_argument("--public", action="store_true", help="Mo them link HTTPS cong cong cho nguoi ngoai Wi-Fi")
    args = parser.parse_args()

    run_server(
        bind_host=args.host,
        port=args.port,
        strict_port=args.strict_port,
        do_build=args.build,
        update_online=args.update_online,
        check_public_ip=args.public_ip,
        read_only=args.read_only,
        public_tunnel=args.public,
        require_login=not args.no_login_wall,
        admin_user=args.admin_user,
        admin_pass=args.admin_pass,
    )


if __name__ == "__main__":
    main()
