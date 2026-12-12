#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PORT="${1:-8080}"
if [ -f "workspace/server.py" ]; then
  exec python3 workspace/server.py --ip 0.0.0.0 --port "$PORT" --build --update-online --public
fi
exec python3 - "$PWD" "$PORT" << 'PYEOF'
import http.server, json, re, shutil, socket, socketserver, subprocess, sys, threading, time
from pathlib import Path

base_dir = Path(sys.argv[1]).resolve()
pref_port = int(sys.argv[2])
html_file = next((base_dir / n for n in ("On_Thi_K76_Triet_MaTran.html", "index.html") if (base_dir / n).exists()), None)
if not html_file:
    print("[LOI] Khong tim thay On_Thi_K76_Triet_MaTran.html trong", base_dir)
    sys.exit(1)

def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

port = pref_port
for p in range(pref_port, pref_port + 20):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("0.0.0.0", p)); port = p; break
        except OSError:
            continue

lan_ip = get_lan_ip()
meta = {"public_url": ""}

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html", "/On_Thi_K76_Triet_MaTran.html"):
            data = html_file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data); return
        if path == "/favicon.ico":
            self.send_response(204); self.end_headers(); return
        if path == "/api/server-info":
            body = json.dumps({"status": "online", "readOnly": True, "isAdmin": False, "lanIp": lan_ip, "port": port, "publicUrl": meta["public_url"]}).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        self.send_response(404); self.end_headers()
    def do_POST(self):
        self.send_response(403); self.end_headers()

class Srv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True

httpd = Srv(("0.0.0.0", port), Handler)
print(f"Server LAN: http://{lan_ip}:{port}/")
t_cmd = ["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"] if shutil.which("cloudflared") else (
    ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"] if shutil.which("ssh") else None
)
if t_cmd:
    proc = subprocess.Popen(t_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, bufsize=1)
    url_re = re.compile(r"(https://(?!admin\.|api\.|www\.)[a-zA-Z0-9.-]+\.(?:trycloudflare\.com|lhr\.life|loca\.lt))")
    def watch():
        for line in proc.stdout:
            m = url_re.search(line)
            if m and not meta["public_url"]:
                meta["public_url"] = m.group(1)
                print("LINK CONG CONG:", meta["public_url"], flush=True)
    threading.Thread(target=watch, daemon=True).start()
httpd.serve_forever()
PYEOF
