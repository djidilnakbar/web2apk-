"""Panel admin lokal. Hanya bisa dibuka di HP ini, tidak ikut ke terowongan internet."""
import html, json, re, secrets, threading, time, urllib.parse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import server

PORT = 8090
FILE = Path.home() / "web2apk" / "users.json"
ENV = server.ROOT / "telegram.env"  # berisi ADMIN_PASSWORD, tidak ikut ke Git
SESSIONS = set()
lock = threading.Lock()


def password():
    """Dibaca setiap kali login, jadi perubahan langsung berlaku."""
    try:
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if line.startswith("ADMIN_PASSWORD="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


def check(value):
    real = password()
    return bool(real) and secrets.compare_digest(value.encode(), real.encode())


def users():
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(data):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(FILE)


STYLE = """:root{--bg:#0b0e17;--card:#131723;--field:#0d1019;--line:#242a3a;--text:#f1f2f7;--mute:#8d93a8;
--gold:#d8b56a;--grad:linear-gradient(110deg,#f1d996,#c49a47);--ok:#5fc98a;--bad:#f08a95}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-tap-highlight-color:transparent}
main{max-width:460px;margin:auto;padding:22px 16px calc(108px + env(safe-area-inset-bottom))}
svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
header{display:flex;align-items:center;gap:14px}
.logo{display:grid;place-items:center;width:52px;height:52px;border-radius:16px;background:#1a2031;border:1px solid var(--line);color:var(--gold)}
.logo svg{width:27px;height:27px}
h1{font-size:21px;line-height:1.25}header p{font-size:13px;color:var(--mute)}
.pill{margin-left:auto;display:flex;align-items:center;gap:7px;border:1px solid var(--line);border-radius:99px;padding:5px 12px;font-size:12px;color:var(--gold)}
.pill i{width:7px;height:7px;border-radius:50%;background:var(--ok)}
.bar{height:3px;border-radius:3px;background:var(--grad);margin:18px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px;margin-bottom:14px}
h2{display:flex;align-items:center;gap:9px;font-size:12px;letter-spacing:2px;text-transform:uppercase;color:var(--gold);margin-bottom:16px}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:14px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px}
.stat svg{color:var(--gold)}.stat b{display:block;font-size:28px;margin-top:8px;line-height:1.1}.stat span{font-size:12px;color:var(--mute)}
label{display:block;font-size:13px;color:var(--mute);margin-bottom:14px}
.field{display:flex;align-items:center;gap:10px;margin-top:6px;padding:0 14px;background:var(--field);border:1px solid var(--line);border-radius:12px;color:var(--mute)}
.field:focus-within{border-color:var(--gold);color:var(--gold)}
input{flex:1;min-width:0;background:none;border:0;outline:0;color:var(--text);font:inherit;padding:14px 0}
button{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;padding:14px;border:0;border-radius:12px;font:700 15px system-ui,sans-serif;cursor:pointer;background:var(--grad);color:#171206}
button:active{transform:scale(.985)}button:focus-visible{outline:2px solid var(--text);outline-offset:2px}
.ghost{background:none;border:1px solid var(--line);color:var(--mute)}
.user{display:flex;align-items:center;gap:12px;padding:13px 0;border-top:1px solid var(--line)}
.ava{display:grid;place-items:center;width:42px;height:42px;border-radius:13px;background:#1a2031;color:var(--gold);font-weight:700;flex:none}
.who{flex:1;min-width:0}.who b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.who small{color:var(--mute);font-size:12px}
.del{width:40px;height:40px;padding:0;flex:none;background:none;border:1px solid #4a2a36;color:var(--bad)}
.del.arm{width:auto;padding:0 12px;background:var(--bad);color:#210a0e;font-size:13px}
.note{display:flex;align-items:center;gap:10px;border-radius:12px;padding:12px 14px;margin-bottom:14px;font-size:14px;border:1px solid}
.note.ok{color:var(--ok);background:#12231d;border-color:#24503a}.note.bad{color:var(--bad);background:#241419;border-color:#55303a}
.empty{text-align:center;color:var(--mute);padding:22px 0;border-top:1px solid var(--line);font-size:14px}
.login{text-align:center;padding:34px 22px}.login .logo{margin:0 auto 16px}.login h1{margin-bottom:2px}
.login>p{color:var(--mute);font-size:13px;margin-bottom:24px}.login label{text-align:left}
nav{position:fixed;left:0;right:0;bottom:0;background:#10141f;border-top:1px solid var(--line);padding:8px 8px calc(8px + env(safe-area-inset-bottom))}
nav div{display:grid;grid-template-columns:repeat(4,1fr);max-width:460px;margin:auto}
nav a{display:flex;flex-direction:column;align-items:center;gap:4px;padding:7px 0;border-radius:12px;color:var(--mute);text-decoration:none;font-size:11px;font-weight:600}
nav a svg{width:22px;height:22px}nav a[aria-current]{color:var(--gold);background:#1a2031}
.link{display:flex;align-items:center;justify-content:space-between;color:var(--gold);text-decoration:none;font-size:13px;font-weight:600;padding-top:14px;border-top:1px solid var(--line)}
.info{display:flex;justify-content:space-between;gap:14px;padding:13px 0;border-top:1px solid var(--line);font-size:14px}
.info span{color:var(--mute)}.info b{font-weight:600;text-align:right;word-break:break-all}
input::placeholder{color:#666d82}
.eye{width:38px;height:38px;padding:0;margin-right:-8px;flex:none;background:none;color:var(--mute)}.eye[aria-pressed=true]{color:var(--gold)}
[hidden]{display:none!important}"""

SCRIPT = """const m=document.querySelector('.eye');if(m)m.onclick=()=>{const i=m.parentElement.querySelector('input'),v=i.type==='password';
i.type=v?'text':'password';m.setAttribute('aria-pressed',v);m.setAttribute('aria-label',v?'Sembunyikan password':'Tampilkan password');i.focus()};
document.addEventListener('click',e=>{const b=e.target.closest('.del');
if(!b||b.classList.contains('arm'))return;e.preventDefault();b.classList.add('arm');b.textContent='Hapus?';
const old=b.dataset.icon;setTimeout(()=>{b.classList.remove('arm');b.innerHTML=old},3000)});
document.querySelectorAll('.del').forEach(b=>b.dataset.icon=b.innerHTML);
const s=document.getElementById('cari');if(s)s.addEventListener('input',()=>{let n=0;
document.querySelectorAll('.user').forEach(r=>{r.hidden=!r.dataset.q.includes(s.value.toLowerCase());n+=!r.hidden});
document.getElementById('nihil').hidden=n>0})"""

ICONS = {
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "home": '<path d="m3 11 9-7.5 9 7.5M5.5 9.5V20h13V9.5M10 20v-6h4v6"/>',
    "shield": '<path d="M12 2.5 20 7v10l-8 4.5L4 17V7z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.5-3.7 3-5.5 6.5-5.5s6 1.8 6.5 5.5M16 4.8a3.5 3.5 0 0 1 0 6.4M18 14.8c2 .7 3.2 2.4 3.5 5.2"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c.7-4 3.7-6 8-6s7.3 2 8 6"/>',
    "add": '<circle cx="10" cy="8" r="4"/><path d="M3 21c.6-4 3.2-6 7-6 1.6 0 3 .4 4.200 1.1M18 14v6M15 17h6"/>',
    "id": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M7 10h4M7 14h7M16 10h1"/>',
    "lock": '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.500"/>',
    "box": '<path d="m12 3 8.500 4.500v9L12 21l-8.500-4.500v-9zM3.500 7.500 12 12l8.500-4.500M12 12v9"/>',
    "search": '<circle cx="11" cy="11" r="6.500"/><path d="m16 16 4.500 4.500"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6.500 7l1 13h9l1-13M10 11v5M14 11v5"/>',
    "out": '<path d="M14 4H5v16h9M10 12h11M17.500 8.500 21 12l-3.500 3.500"/>',
    "ok": '<circle cx="12" cy="12" r="9"/><path d="m8 12.500 2.700 2.700L16 9.500"/>',
    "bad": '<circle cx="12" cy="12" r="9"/><path d="M12 7.500v5.500M12 16.500v.01"/>',
}
TABS = {"home": ("Beranda", "home"), "add": ("Tambah", "add"),
        "users": ("Pengguna", "users"), "account": ("Akun", "user")}
NOTES = {"add": "Akses berhasil diberikan", "remove": "Akses pengguna dicabut"}


def icon(name):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def note(msg, kind="bad"):
    return f'<div class="note {kind}" role="status">{icon(kind)}<span>{msg}</span></div>' if msg else ""


def field(label, ico, attrs, extra=""):
    return f'<label>{label}<span class="field">{icon(ico)}<input {attrs}>{extra}</span></label>'


def page(body):
    return ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="theme-color" content="#0b0e17"><title>Admin Web ke APK</title>'
            f'<style>{STYLE}</style></head><body><main>{body}</main><script>{SCRIPT}</script></body></html>').encode()


def login_view(msg=""):
    return page(f'<form class="card login" method="post" action="/login" style="margin-top:8vh">'
                f'<div class="logo">{icon("shield")}</div><h1>Panel Admin</h1><p>Web ke APK</p>{note(msg)}'
                + field("Password admin", "lock", 'type="password" name="password" placeholder="Masukkan password admin" '
                        'autocomplete="current-password" autocapitalize="off" required',
                        f'<button type="button" class="eye" aria-label="Tampilkan password" aria-pressed="false">{icon("eye")}</button>')
                + '<button>Masuk</button></form>')


def apk_count(uid):
    return len(list(server.OUT.glob(f"u{uid}.*"))) if server.OUT.is_dir() else 0


def user_row(uid, name, count, removable=True):
    label = name or "Tanpa nama"
    key = html.escape(f"{label} {uid}".lower())
    safe = html.escape(uid)
    button = (f'<form method="post" action="/remove"><input type="hidden" name="id" value="{safe}">'
              f'<button class="del" aria-label="Hapus akses">{icon("trash")}</button></form>') if removable else ""
    return (f'<div class="user" data-q="{key}"><div class="ava">{html.escape(label[0].upper())}</div>'
            f'<div class="who"><b>{html.escape(label)}</b><small>ID {safe} &middot; {count} APK</small></div>{button}</div>')


def panel_view(msg="", kind="bad", tab="home"):
    tab = tab if tab in TABS else "home"
    data = users()
    counts = {uid: apk_count(uid) for uid in data}
    empty = '<p class="empty">Belum ada pengguna</p>'
    if tab == "home":
        recent = "".join(user_row(u, n, counts[u], False) for u, n in list(data.items())[::-1][:3])
        body = (f'<div class="stats"><div class="stat">{icon("users")}<b>{len(data)}</b><span>Pengguna diizinkan</span></div>'
                f'<div class="stat">{icon("box")}<b>{sum(counts.values())}</b><span>APK milik pengguna</span></div></div>'
                f'<section class="card"><h2>{icon("users")}Pengguna terbaru</h2>{recent or empty}'
                '<a class="link" href="/?tab=users"><span>Lihat semua pengguna</span><span>&rsaquo;</span></a></section>')
    elif tab == "users":
        rows = "".join(user_row(u, n, counts[u]) for u, n in data.items())
        search = (f'<label><span class="field">{icon("search")}<input id="cari" placeholder="Cari nama atau ID" '
                  'aria-label="Cari pengguna"></span></label>') if data else ""
        listing = (rows + '<p class="empty" id="nihil" hidden>Pengguna tidak ditemukan</p>') if data else empty
        body = f'<section class="card"><h2>{icon("users")}Daftar pengguna ({len(data)})</h2>{search}{listing}</section>'
    elif tab == "add":
        body = (f'<form class="card" method="post" action="/add"><h2>{icon("add")}Tambah pengguna</h2>'
                + field("ID Telegram", "id", 'name="id" inputmode="numeric" pattern="[0-9]{5,15}" placeholder="Contoh: 123456789" required')
                + field("Nama (opsional)", "user", 'name="name" maxlength="40" placeholder="Nama pengguna"')
                + f'<button>{icon("ok")}Beri akses</button></form>')
    else:
        info = [("Peran", "Administrator"), ("Alamat panel", f"localhost:{PORT}"),
                ("Jangkauan", "Hanya HP ini"), ("Berkas data", str(FILE))]
        rows = "".join(f'<div class="info"><span>{k}</span><b>{html.escape(v)}</b></div>' for k, v in info)
        body = (f'<section class="card"><h2>{icon("shield")}Informasi panel</h2>{rows}</section>'
                f'<form method="post" action="/logout"><button class="ghost">{icon("out")}Keluar</button></form>')
    links = "".join(
        f'<a href="/?tab={key}"' + (' aria-current="page"' if key == tab else "") + f'>{icon(ico)}{label}</a>'
        for key, (label, ico) in TABS.items())
    return page(
        f'<header><div class="logo">{icon("shield")}</div><div><h1>{TABS[tab][0]}</h1><p>Panel Admin Web ke APK</p></div>'
        '<span class="pill"><i></i>Aktif</span></header><div class="bar"></div>'
        f'{note(msg, kind)}{body}<nav aria-label="Menu utama"><div>{links}</div></nav>')


class Admin(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body=b"", code=200, cookie=None, to=None):
        self.send_response(code)
        if to:
            self.send_header("Location", to)
        if cookie is not None:
            self.send_header("Set-Cookie", f"adm={cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def session(self):
        c = SimpleCookie(self.headers.get("Cookie", "")).get("adm")
        return c.value if c and c.value in SESSIONS else ""

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if not self.host_ok() or u.path != "/":
            return self.reply(code=404)
        q = urllib.parse.parse_qs(u.query)
        msg = NOTES.get(q.get("ok", [""])[0], "")
        tab = q.get("tab", ["home"])[0]
        self.reply(panel_view(msg, "ok", tab) if self.session() else login_view())

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.host_ok() or (origin and origin != "http://" + self.headers["Host"]):
            return self.reply(code=403)
        size = min(int(self.headers.get("Content-Length", 0)), 2000)
        q = {k: v[0].strip() for k, v in urllib.parse.parse_qs(self.rfile.read(size).decode()).items()}
        if self.path == "/login":
            with lock:
                if not check(q.get("password", "")):
                    time.sleep(2)  # memperlambat tebakan
                    return self.reply(login_view("Password salah"), 401)
            token = secrets.token_urlsafe(24)
            SESSIONS.add(token)
            return self.reply(code=303, cookie=token, to="/")
        if not self.session():
            return self.reply(code=303, to="/")
        if self.path == "/logout":
            SESSIONS.discard(self.session())
            return self.reply(code=303, to="/")
        uid = q.get("id", "")
        if not re.fullmatch(r"[0-9]{5,15}", uid):
            return self.reply(panel_view("ID harus berupa angka", tab="add"), 400)
        with lock:
            data = users()
            if self.path == "/add":
                data[uid] = q.get("name", "")[:40]
            elif self.path == "/remove":
                data.pop(uid, None)
            save(data)
        self.reply(code=303, to="/?tab=users&ok=" + self.path[1:])


def start():
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Admin)
    except OSError:
        return print(f"  Panel admin gagal: port {PORT} sedang dipakai")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"  Panel admin: http://localhost:{PORT}")
