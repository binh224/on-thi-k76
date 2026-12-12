@echo off
chcp 65001 >nul
title On Thi K76 HNUE - Web Server Chia Se (Khong Admin)
cd /d "%~dp0"

set "PYCMD="
where py >nul 2>nul && set "PYCMD=py -3"
if not defined PYCMD (
  where python >nul 2>nul && set "PYCMD=python"
)
if not defined PYCMD (
  echo [LOI] May ban chua cai Python 3. Hay cai Python tu python.org hoac Microsoft Store.
  pause
  exit /b 1
)

echo ============================================================
echo   SERVER ON THI K76 - HE THONG DANG NHAP & QUAN TRI ADMIN
echo   [1] Mo LINK CONG CONG (HTTPS + Bat buoc Dang nhap/Dang ky)
echo   [2] Chi mo LAN/Wi-Fi (IP noi bo + Bat buoc Dang nhap)
echo   [3] Che do Khach Chi Doc (Vao thang khong can dang nhap)
echo ============================================================
set "MODE=1"
set /p MODE="Nhap 1, 2 hoac 3 [mac dinh 1]: "

if exist "%~dp0workspace\server.py" (
  if "%MODE%"=="3" (
    %PYCMD% "%~dp0workspace\server.py" --ip 0.0.0.0 --port 8080 --build --update-online --read-only --public
  ) else if "%MODE%"=="2" (
    %PYCMD% "%~dp0workspace\server.py" --ip 0.0.0.0 --port 8080 --build --update-online
  ) else (
    %PYCMD% "%~dp0workspace\server.py" --ip 0.0.0.0 --port 8080 --build --update-online --public
  )
) else (
  %PYCMD% -c "import pathlib,sys; s=pathlib.Path(sys.argv[1]).read_text(encoding='utf-8',errors='ignore'); exec(s.split('#__PY_'+'START__')[1])" "%~f0" "%~dp0" "%MODE%"
)
echo.
pause
exit /b 0

#__PY_START__
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

base_dir = Path(sys.argv[2]).resolve()
mode = sys.argv[3].strip() if len(sys.argv) > 3 else "2"

html_file = None
for cand in ("On_Thi_K76_Triet_MaTran.html", "index.html"):
    p = base_dir / cand
    if p.exists():
        html_file = p
        break

if not html_file:
    print("[LOI] Khong tim thay file 'On_Thi_K76_Triet_MaTran.html' trong thu muc:")
    print(f"      {base_dir}")
    print("Hay dat file HTML cung thu muc voi Chay_Server_IP.bat roi chay lai!")
    sys.exit(1)


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "127.0.0.1"


def pick_port(preferred=8080):
    for p in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", p))
                return p
            except OSError:
                continue
    return preferred


port = pick_port(8080)
lan_ip = get_lan_ip()
meta = {"public_url": ""}


class SafeReadOnlyHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stdout.write(f"[{time.strftime('%H:%M:%S')}] {self.client_address[0]} -> {fmt % args}\n")
        sys.stdout.flush()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html", "/On_Thi_K76_Triet_MaTran.html"):
            data = html_file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path == "/api/server-info":
            st = html_file.stat()
            payload = json.dumps({
                "status": "online",
                "readOnly": True,
                "isAdmin": False,
                "lanIp": lan_ip,
                "allIps": [lan_ip],
                "publicUrl": meta.get("public_url", ""),
                "port": port,
                "url": f"http://{lan_ip}:{port}/",
                "htmlSize": st.st_size,
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        self.send_response(403)
        self.end_headers()


class ThreadedServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


httpd = ThreadedServer(("0.0.0.0", port), SafeReadOnlyHandler)
print("\n" + "=" * 62)
print("  SERVER DOC LAP DA SAN SANG (KHONG QUYEN ADMIN)")
print("=" * 62)
print(f"  - File phuc vu        : {html_file.name}")
print(f"  - Mo tren may nay     : http://127.0.0.1:{port}/")
print(f"  - Mo trong Wi-Fi/LAN  : http://{lan_ip}:{port}/")
print("  - Bao mat             : Chi phuc vu trang on thi (khong lo file Downloads)")
print("=" * 62 + "\n")

tunnel_proc = None
if mode != "1":
    t_cmd = None
    if shutil.which("cloudflared"):
        t_cmd = ["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"]
    elif shutil.which("ssh"):
        null_hosts = "NUL" if os.name == "nt" else "/dev/null"
        t_cmd = [
            "ssh", "-o", "StrictHostKeyChecking=no", "-o", f"UserKnownHostsFile={null_hosts}",
            "-o", "ServerAliveInterval=30", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"
        ]
    elif shutil.which("npx"):
        t_cmd = ["npx", "--yes", "localtunnel", "--port", str(port)]

    if t_cmd:
        print(f"[NET] Dang mo duong ham HTTPS cong cong qua {t_cmd[0]}... Xin cho vai giay...")
        tunnel_proc = subprocess.Popen(
            t_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, text=True, bufsize=1
        )
        url_re = re.compile(r"(https://(?!admin\.|api\.|www\.)[a-zA-Z0-9.-]+\.(?:trycloudflare\.com|lhr\.life|loca\.lt))")

        def watch_tunnel():
            announced = False
            for line in tunnel_proc.stdout:
                m = url_re.search(line)
                if m and not announced:
                    announced = True
                    meta["public_url"] = m.group(1)
                    print("\n" + "*" * 62)
                    print("  LINK CONG CONG CHO NGUOI KHAC TRUY CAP (0 QUYEN ADMIN):")
                    print(f"  >> {meta['public_url']}")
                    print("*" * 62 + "\n")
                    sys.stdout.flush()

        threading.Thread(target=watch_tunnel, daemon=True).start()
    else:
        print("[CANH BAO] May chua co cloudflared / ssh / npx nen chi mo duoc qua Wi-Fi/LAN.")

try:
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\n[STOP] Da tat server.")
    if tunnel_proc:
        tunnel_proc.terminate()
    httpd.server_close()
