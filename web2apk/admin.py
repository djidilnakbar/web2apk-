"""Panel admin lokal. Hanya bisa dibuka di HP ini, tidak ikut ke terowongan internet."""
import html, json, re, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import server

PORT = 0  # diisi acak saat panel dijalankan
FILE = Path.home() / "web2apk" / "users.json"
lock = threading.Lock()
SETTINGS = None  # diisi bot: SETTINGS.owner(), SETTINGS.masked(), SETTINGS.apply(token, owner)


def users():
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


UNITS = {"menit": 60, "jam": 3600, "hari": 86400, "bulan": 2592000}  # 1 bulan = 30 hari


def expiry():
    """Batas masa aktif tiap pengguna. Yang tidak tercatat berarti permanen."""
    try:
        return json.loads(FILE.with_name("expiry.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def set_expiry(uid, until):
    """until=None berarti permanen."""
    data = expiry()
    data.pop(uid, None)
    if until is not None:
        data[uid] = int(until)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_name("expiry.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(FILE.with_name("expiry.json"))


def expired(uid):
    try:
        until = expiry().get(uid)
    except (OSError, ValueError):
        return True  # berkas rusak: akses ditahan, bukan dibuka
    return until is not None and until <= time.time()


def seconds(amount, unit):
    """Lama waktu dalam detik, atau 0 jika isian tidak valid."""
    if not re.fullmatch(r"[0-9]{1,4}", amount) or unit not in UNITS:
        return 0
    return int(amount) * UNITS[unit]


def extend(uid, extra):
    """Masih aktif: ditambahkan ke sisa waktu. Habis atau permanen: dihitung dari sekarang."""
    set_expiry(uid, max(expiry().get(uid) or 0, time.time()) + extra)


def reduce(uid, less):
    """Kurangi sisa waktu. False jika permanen atau sudah habis. Paling rendah: habis sekarang."""
    until, now = expiry().get(uid), time.time()
    if until is None or until <= now:
        return False
    set_expiry(uid, max(until - less, now))
    return True


def date(stamp):
    return time.strftime("%d-%m-%Y, %H:%M", time.localtime(stamp))


def remaining(left):
    minutes = max(1, int(-(-left // 60)))
    days, rest = divmod(minutes, 1440)
    hours, minutes = divmod(rest, 60)
    parts = [(days, "hari"), (hours, "jam"), (minutes, "menit")]
    return " ".join(f"{n} {u}" for n, u in parts if n) if days == 0 else f"{days} hari {hours} jam"


def status(uid):
    """(kelas warna, teks ringkas)"""
    until = expiry().get(uid)
    if until is None:
        return "ok", "Permanen"
    left = until - time.time()
    if left <= 0:
        return "bad", "Waktu habis"
    return ("warn" if left < 86400 else "ok"), "Sisa " + remaining(left)


def save(data):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(FILE)


STYLE = """:root{color-scheme:dark;--bg:#0b0e17;--card:#131723;--field:#0d1019;--line:#242a3a;--text:#f1f2f7;--mute:#8d93a8;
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
a.stat{color:inherit;text-decoration:none}.stat svg{color:var(--gold)}.stat b{display:block;font-size:28px;margin-top:8px;line-height:1.1}.stat span{font-size:12px;color:var(--mute)}
label{display:block;font-size:13px;color:var(--mute);margin-bottom:14px}
.field{display:flex;align-items:center;gap:10px;margin-top:6px;padding:0 14px;background:var(--field);border:1px solid var(--line);border-radius:12px;color:var(--mute)}
.field:focus-within{border-color:var(--gold);color:var(--gold)}
input{flex:1;min-width:0;background:none;border:0;outline:0;color:var(--text);font:inherit;padding:14px 0}
button{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;padding:14px;border:0;border-radius:12px;font:700 15px system-ui,sans-serif;cursor:pointer;background:var(--grad);color:#171206}
button:active{transform:scale(.985)}button:focus-visible{outline:2px solid var(--text);outline-offset:2px}
.user{display:flex;align-items:center;gap:12px;padding:13px 0;border-top:1px solid var(--line)}
.ava{display:grid;place-items:center;width:42px;height:42px;border-radius:13px;background:#1a2031;color:var(--gold);font-weight:700;flex:none}
.who{flex:1;min-width:0}.who b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.who small{color:var(--mute);font-size:12px}
.del{width:40px;height:40px;padding:0;flex:none;background:none;border:1px solid #4a2a36;color:var(--bad)}
.open{display:flex;align-items:center;gap:12px;flex:1;min-width:0;color:inherit;text-decoration:none}
.go{color:var(--mute);font-size:22px}.user.solo{border:0;padding-top:0}
.get{display:grid;place-items:center;width:40px;height:40px;flex:none;border-radius:12px;background:var(--grad);color:#171206}
.del.all{width:100%;height:44px;margin-top:6px;font-size:14px}
.del.arm:not(.all){width:auto}.del.arm{padding:0 12px;background:var(--bad);color:#210a0e;font-size:13px}
.note{display:flex;align-items:center;gap:10px;border-radius:12px;padding:12px 14px;margin-bottom:14px;font-size:14px;border:1px solid}
.note.ok{color:var(--ok);background:#12231d;border-color:#24503a}.note.bad{color:var(--bad);background:#241419;border-color:#55303a}
.empty{text-align:center;color:var(--mute);padding:22px 0;border-top:1px solid var(--line);font-size:14px}
nav{position:fixed;left:0;right:0;bottom:0;background:#10141f;border-top:1px solid var(--line);padding:8px 8px calc(8px + env(safe-area-inset-bottom))}
nav div{display:grid;grid-template-columns:repeat(4,1fr);max-width:460px;margin:auto}
nav a{display:flex;flex-direction:column;align-items:center;gap:4px;padding:7px 0;border-radius:12px;color:var(--mute);text-decoration:none;font-size:11px;font-weight:600}
nav a svg{width:22px;height:22px}nav a[aria-current]{color:var(--gold);background:#1a2031}
.link{display:flex;align-items:center;justify-content:space-between;color:var(--gold);text-decoration:none;font-size:13px;font-weight:600;padding-top:14px;border-top:1px solid var(--line)}
.info{display:flex;justify-content:space-between;gap:14px;padding:13px 0;border-top:1px solid var(--line);font-size:14px}
.info span{color:var(--mute)}.info b{font-weight:600;text-align:right;word-break:break-all}
input::placeholder{color:#666d82}
[hidden]{display:none!important}
a.logo{text-decoration:none;-webkit-tap-highlight-color:transparent}
.close{margin-left:auto;display:grid;place-items:center;width:40px;height:40px;border-radius:12px;border:1px solid var(--line);color:var(--mute);-webkit-tap-highlight-color:transparent}
input[readonly]{caret-color:transparent}.field:has(input[readonly]){border-color:var(--line);color:var(--mute)}
#ubah.save{background:linear-gradient(110deg,#8fe3b2,#3fae74);color:#06180e}
#ubah.cancel{background:rgba(240,138,149,.1);border:1px solid rgba(240,138,149,.5);color:#f08a95}
.note{position:fixed;top:calc(10px + env(safe-area-inset-top,0px));left:50%;right:auto;transform:translateX(-50%);width:max-content;max-width:calc(100% - 32px);margin:0;z-index:99;display:flex;align-items:center;justify-content:center;gap:6px;padding:7px 13px;border-radius:99px;font:500 12px/1.35 system-ui,sans-serif;text-align:left;box-shadow:0 6px 18px #0009;animation:toast .18s ease-out}
.note svg{width:14px;height:14px}
@keyframes toast{from{opacity:0;translate:0 -6px}}
.who small.ok,.info b.ok{color:var(--ok)}.who small.warn,.info b.warn{color:var(--gold)}.who small.bad,.info b.bad{color:var(--bad)}
.who small.tag{display:block;font-weight:600}
.chips{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:14px 0}
.chips button,.ghost{background:#1a2031;border:1px solid var(--line);color:var(--gold);padding:12px 4px;font-size:13px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:10px}
select{width:100%;margin-top:6px;padding:14px;background:var(--field);border:1px solid var(--line);border-radius:12px;color:var(--text);font:inherit}
.gap{margin-top:10px}.del.wide{width:100%;height:46px;margin-top:10px}
.hint{font-size:12px;color:var(--mute);margin-bottom:12px}
.chips{margin:0 0 8px}.chips.minus{margin-bottom:16px}
.chips.minus button{padding:12px 4px;background:rgba(240,138,149,.08);border:1px solid #4a2a36;color:var(--bad)}
.danger{background:none;border:1px solid #4a2a36;color:var(--bad)}.danger.wide{margin-top:10px}
.ask{position:fixed;inset:0;z-index:100;display:grid;place-items:center;padding:24px;background:rgba(4,6,12,.72);backdrop-filter:blur(4px);animation:fade .18s ease-out}
.box{width:100%;max-width:340px;background:var(--card);border:1px solid var(--line);border-radius:22px;padding:24px 20px 20px;text-align:center;box-shadow:0 24px 60px #000b;animation:pop .2s ease-out}
.box h3{font-size:18px;margin-bottom:6px}.box p{color:var(--mute);font-size:14px;margin-bottom:20px}
.box .two button{padding:13px}.box .no{background:#1a2031;border:1px solid var(--line);color:var(--text)}
.box.risk .yes{background:var(--bad);color:#210a0e}
@keyframes fade{from{opacity:0}}@keyframes pop{from{opacity:0;transform:scale(.94)}}
.card form .ghost.gap{margin-top:0}
input:-webkit-autofill,input:-webkit-autofill:hover,input:-webkit-autofill:focus,input:-webkit-autofill:active,textarea:-webkit-autofill,textarea:-webkit-autofill:hover,textarea:-webkit-autofill:focus,textarea:-webkit-autofill:active,select:-webkit-autofill,select:-webkit-autofill:hover,select:-webkit-autofill:focus,select:-webkit-autofill:active{-webkit-text-fill-color:#f1f2f7!important;-webkit-box-shadow:0 0 0 1000px #0d1019 inset!important;caret-color:#f1f2f7;transition:background-color 99999s ease-out,color 99999s ease-out}
select option{background:#131723;color:#f1f2f7}
::selection{background:#d8b56a59;color:#fff}"""

SCRIPT = """const u=document.getElementById('ubah');if(u){
const f=document.getElementById('bot'),inputs=[...f.querySelectorAll('input:not([type=hidden])')],token=inputs[0];
const set=(text,type,look)=>{u.querySelector('span').textContent=text;u.type=type;u.className=look};
const lock=v=>inputs.forEach(i=>i.readOnly=v);
const changed=()=>inputs.some(i=>i.value!==i.defaultValue&&!(i===token&&!i.value));
token.addEventListener('focus',()=>{if(!token.readOnly&&token.value===token.defaultValue)token.select()});
f.addEventListener('input',()=>changed()?set('Simpan Perubahan','submit','save'):set('Batalkan Perubahan','button','cancel'));
u.addEventListener('click',e=>{if(u.type==='submit')return;e.preventDefault();
if(token.readOnly){lock(false);set('Batalkan Perubahan','button','cancel')}
else{f.reset();lock(true);set('Edit Perubahan','button','')}})}
const t=document.querySelector('.note');if(t){setTimeout(()=>t.remove(),1000);
const q=new URL(location.href);if(q.searchParams.has('ok')){q.searchParams.delete('ok');history.replaceState(null,'',q)}}
document.addEventListener('click',e=>{const b=e.target.closest('.del');
if(!b||b.classList.contains('arm'))return;e.preventDefault();b.classList.add('arm');b.textContent=b.dataset.ask||'Hapus?';
const old=b.dataset.icon;setTimeout(()=>{b.classList.remove('arm');b.innerHTML=old},3000)});
document.querySelectorAll('.del').forEach(b=>b.dataset.icon=b.innerHTML);
const s=document.getElementById('cari');if(s)s.addEventListener('input',()=>{let n=0;
document.querySelectorAll('.user').forEach(r=>{r.hidden=!r.dataset.q.includes(s.value.toLowerCase());n+=!r.hidden});
document.getElementById('nihil').hidden=n>0})
history.scrollRestoration='manual';
const page=()=>document.querySelector('h1').textContent;
try{const k=JSON.parse(sessionStorage.getItem('pos'));sessionStorage.removeItem('pos');
if(k&&k.page===page())scrollTo({top:k.y,behavior:'instant'})}catch(e){}
const keep=()=>{try{sessionStorage.setItem('pos',JSON.stringify({page:page(),y:scrollY}))}catch(e){}};
const SIZE={menit:60,jam:3600,hari:86400,bulan:2592000};
function question(f,b){
if(f.elements.do&&f.elements.do.value==='end')return['Akhiri akses?','Pengguna tidak bisa memakai bot sampai diberi waktu lagi.',true];
if(f.elements.do&&f.elements.do.value==='forever')return['Jadikan permanen?','Akses pengguna tidak akan dibatasi waktu.',false];
const less=b.name==='less'||b.value==='sub',quick=b.name==='less'||b.name==='quick';
const n=Number(quick?b.value:f.elements.amount.value),unit=quick?'hari':f.elements.unit.value;
if(!n)return null;
const over=less&&n*SIZE[unit]>=Number(f.dataset.left);
return[less?'Kurangi waktu?':'Tambah waktu?',n+' '+unit+(less?' akan dikurangi.':' akan ditambahkan.')+(over?' Sisa waktu habis dan akses langsung berakhir.':''),less]}
function ask(title,text,risk,ok){
const d=document.createElement('div');d.className='ask';d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');
d.innerHTML='<div class="box'+(risk?' risk':'')+'"><h3></h3><p></p><div class="two"><button type="button" class="no">Batal</button><button type="button" class="yes">Oke</button></div></div>';
d.querySelector('h3').textContent=title;d.querySelector('p').textContent=text;
const close=()=>{d.remove();removeEventListener('keydown',esc)},esc=e=>{if(e.key==='Escape')close()};
d.addEventListener('click',e=>{if(e.target===d||e.target.closest('.no'))close();else if(e.target.closest('.yes')){close();ok()}});
addEventListener('keydown',esc);document.body.append(d);d.querySelector('.no').focus({preventScroll:true})}
let agreed=false;
document.addEventListener('submit',e=>{const f=e.target,b=e.submitter;
if(!agreed&&f.getAttribute('action')==='/time'){const q=question(f,b);
if(q){e.preventDefault();document.activeElement.blur();ask(...q,()=>{agreed=true;f.requestSubmit(b||undefined);agreed=false});return}}
keep()})"""

ICONS = {
    "minus": '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.500 2"/>',
    "home": '<path d="m3 11 9-7.5 9 7.5M5.5 9.5V20h13V9.5M10 20v-6h4v6"/>',
    "shield": '<path d="M12 2.5 20 7v10l-8 4.5L4 17V7z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.5-3.7 3-5.5 6.5-5.5s6 1.8 6.5 5.5M16 4.8a3.5 3.5 0 0 1 0 6.4M18 14.8c2 .7 3.2 2.4 3.5 5.2"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c.7-4 3.7-6 8-6s7.3 2 8 6"/>',
    "add": '<circle cx="10" cy="8" r="4"/><path d="M3 21c.6-4 3.2-6 7-6 1.6 0 3 .4 4.200 1.1M18 14v6M15 17h6"/>',
    "id": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M7 10h4M7 14h7M16 10h1"/>',
    "box": '<path d="m12 3 8.500 4.500v9L12 21l-8.500-4.500v-9zM3.500 7.500 12 12l8.500-4.500M12 12v9"/>',
    "search": '<circle cx="11" cy="11" r="6.500"/><path d="m16 16 4.500 4.500"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6.500 7l1 13h9l1-13M10 11v5M14 11v5"/>',
    "down": '<path d="M12 4v11m-5-5 5 5 5-5M5 20h14"/>',
    "ok": '<circle cx="12" cy="12" r="9"/><path d="m8 12.500 2.700 2.700L16 9.500"/>',
    "bad": '<circle cx="12" cy="12" r="9"/><path d="M12 7.500v5.500M12 16.500v.01"/>',
}
TABS = {"home": ("Beranda", "home"), "add": ("Tambah", "add"),
        "users": ("Pengguna", "users"), "account": ("Info", "user")}
NOTES = {"add": "Akses berhasil diberikan", "remove": "Akses pengguna dicabut",
         "settings": "Pengaturan bot disimpan.", "history": "Riwayat dihapus", "time": "Masa aktif diperbarui",
         "plus": "Waktu berhasil ditambahkan", "minus": "Waktu berhasil dikurangi", "end": "Akses telah diakhiri"}


def icon(name):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def note(msg, kind="bad"):
    return f'<div class="note {kind}" role="status">{icon(kind)}<span>{msg}</span></div>' if msg else ""


def field(label, ico, attrs, extra=""):
    return f'<label>{label}<span class="field">{icon(ico)}<input autocomplete="off" {attrs}>{extra}</span></label>'


def page(body):
    return ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="theme-color" content="#0b0e17"><title>Admin Web2Apk</title>'
            f'<style>{STYLE}</style></head><body><main>{body}</main><script>{SCRIPT}</script></body></html>').encode()


history_lock = threading.Lock()


def history():
    """Semua APK yang pernah dibuat, terbaru di akhir."""
    try:
        return json.loads(FILE.with_name("builds.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # belum ada catatan: ambil dari berkas APK yang sudah ada
        files = sorted(server.OUT.glob("u*.apk"), key=lambda p: p.stat().st_mtime) if server.OUT.is_dir() else []
        return [{"uid": p.name.split(".")[0][1:], "name": p.name.split(".", 1)[1][:-4],
                 "time": p.stat().st_mtime, "size": p.stat().st_size, "file": p.name} for p in files]


def record(uid, path, info):
    """Catat satu pembuatan APK."""
    with history_lock:
        data = history()
        if not FILE.with_name("builds.json").is_file():  # berkas baru ini sudah ikut terbaca
            data = [d for d in data if not (d["uid"] == uid and f"u{uid}.{d['name']}.apk" == path.name)]
        data.append({"uid": uid, "name": (str(info.get("name") or "").strip() or str(info.get("id") or "Aplikasi"))[:60],
                     "version": str(info.get("version") or "1.0.0")[:20], "time": time.time(), "size": path.stat().st_size, "file": path.name})
        write_history(data)


def write_history(data):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_name("builds.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(FILE.with_name("builds.json"))


def forget(key):
    """Hapus satu catatan, milik satu pengguna ("uid:..."), atau semuanya ("all")."""
    with history_lock:
        write_history([] if key == "all" else
                      [d for d in history() if key not in (repr(d["time"]), "uid:" + d["uid"])])


def delete_form(key, extra="", label="Hapus riwayat", uid=""):
    return (f'<form method="post" action="/history"><input type="hidden" name="key" value="{key}">'
            f'<input type="hidden" name="uid" value="{uid}"><button class="del{extra}" aria-label="{label}">{icon("trash")}{label if extra else ""}</button></form>')


def downloads(data):
    """Berkas yang bisa diunduh per catatan. Versi lama yang sudah ditimpa tidak punya berkas."""
    found, used = {}, set()
    for item in reversed(data):
        name = item.get("file", "")
        path = server.OUT / name
        if (re.fullmatch(rf"u{item['uid']}\.[A-Za-z0-9_.]+\.apk", name) and name not in used
                and path.is_file() and path.stat().st_size == item["size"]):
            used.add(name)
            found[repr(item["time"])] = path
    return found


def apk_row(item, names, uid="", ready=False):
    size = item["size"]
    size = f"{size / 1048576:.1f} MB" if size >= 1048576 else f"{max(1, round(size / 1024))} KB"
    owner = names.get(item["uid"]) or ("Pemilik" if SETTINGS and item["uid"] == SETTINGS.owner() else f"ID {item['uid']}")
    version = f" &middot; v{html.escape(item['version'])}" if item.get("version") else ""
    get = (f'<a class="get" href="/apk?key={repr(item["time"])}" aria-label="Unduh APK">{icon("down")}</a>'
           if ready else "")
    return (f'<div class="user"><div class="ava">{icon("box")}</div><div class="who"><b>{html.escape(item["name"])}</b>'
            f'<small>{html.escape(owner)}{version} &middot; {size}<br>'
            f'{time.strftime("%d-%m-%Y, %H:%M", time.localtime(item["time"]))}{"" if ready else "<br>Berkas tidak tersedia"}</small></div>{get}{delete_form(repr(item["time"]), uid=uid)}</div>')


def unit_select(selected="hari", permanent=False):
    options = (["permanen"] if permanent else []) + list(UNITS)
    items = "".join(f'<option value="{u}"{" selected" if u == selected else ""}>{u.title()}</option>' for u in options)
    return f'<label>Satuan<select name="unit">{items}</select></label>'


def time_card(uid):
    until = expiry().get(uid)
    kind, text = status(uid)
    end = "Tidak dibatasi" if until is None else date(until)
    hidden = f'<input type="hidden" name="id" value="{uid}">'
    left = until - time.time() if until is not None else 0
    running = left > 0  # hanya waktu yang masih berjalan yang bisa dikurangi
    hint = ("Tambah atau kurangi dari sisa masa aktif." if running else
            "Pengguna permanen. Menambah waktu akan memberi batas, dihitung mulai sekarang." if until is None else
            "Waktu sudah habis. Waktu baru dihitung mulai sekarang.")
    plus = "".join(f'<button name="quick" value="{v}">+{v} hari</button>' for v in (1, 7, 30, 90))
    minus = ""
    if running:
        for v in (1, 7, 30, 90):
            minus += f'<button name="less" value="{v}">&minus;{v} hari</button>'
        minus = f'<div class="chips minus">{minus}</div>'
    take = ('<button class="danger wide" name="do" value="sub">'
            f'{icon("minus")}Kurangi waktu</button>') if running else ""
    stop = (f'<form method="post" action="/time">{hidden}<input type="hidden" name="do" value="end">'
            '<button class="danger wide">Akhiri akses sekarang</button></form>'
            if kind != "bad" else "")
    keep = (f'<form method="post" action="/time">{hidden}<input type="hidden" name="do" value="forever">'
            '<button class="ghost gap">Jadikan permanen</button></form>' if until is not None else "")
    return (f'<section class="card"><h2>{icon("clock")}Masa aktif</h2>'
            f'<div class="info"><span>Status</span><b class="{kind}">{text}</b></div>'
            f'<div class="info"><span>Berakhir</span><b>{end}</b></div></section>'
            f'<section class="card"><h2>{icon("clock")}Atur waktu</h2><p class="hint">{hint}</p>'
            f'<form method="post" action="/time" data-left="{max(0, int(left))}">{hidden}<div class="chips">{plus}</div>{minus}</form>'
            f'<form method="post" action="/time" data-left="{max(0, int(left))}">{hidden}<div class="two">'
            + field("Jumlah", "clock", 'name="amount" inputmode="numeric" pattern="[0-9]{1,4}" placeholder="0" required')
            + unit_select() + f'</div><button name="do" value="add">{icon("add")}Tambah waktu</button>{take}</form></section>'
            + (f'<section class="card"><h2>{icon("shield")}Kontrol akses</h2>{keep}{stop}</section>' if keep or stop else ""))


def user_row(uid, name, count, removable=True):
    label = name or "Tanpa nama"
    key = html.escape(f"{label} {uid}".lower())
    safe = html.escape(uid)
    button = (f'<form method="post" action="/remove"><input type="hidden" name="id" value="{safe}">'
              f'<button class="del" aria-label="Hapus akses">{icon("trash")}</button></form>') if removable else ""
    return (f'<div class="user" data-q="{key}"><a class="open" href="/?tab=apk&uid={safe}"><div class="ava">{html.escape(label[0].upper())}</div>'
            f'<div class="who"><b>{html.escape(label)}</b><small>ID {safe} &middot; {count} APK</small>'
            f'<small class="tag {status(uid)[0]}">{status(uid)[1]}</small></div>'
            f'<span class="go">&rsaquo;</span></a>{button}</div>')


def panel_view(msg="", kind="bad", tab="home", came="home", uid=""):
    came = came if came in TABS else "home"  # tab asal sebelum membuka pengaturan
    tab = tab if tab in TABS or tab == "apk" or (tab == "bot" and SETTINGS) else "home"
    data = users()
    builds = history()
    # uid hanya berlaku di halaman APK, untuk melihat milik satu pengguna
    uid = uid if tab == "apk" and re.fullmatch(r"[0-9]{5,15}", uid) else ""
    counts = {uid: sum(b["uid"] == uid for b in builds) for uid in data}
    today = time.strftime("%d-%m-%Y")
    today_count = sum(time.strftime("%d-%m-%Y", time.localtime(b["time"])) == today for b in builds)
    empty = '<p class="empty">Belum ada pengguna</p>'
    if tab == "home":
        recent = "".join(user_row(u, n, counts[u], False) for u, n in list(data.items())[::-1][:3])
        body = (f'<div class="stats"><div class="stat">{icon("users")}<b>{sum(not expired(u) for u in data)}</b><span>Pengguna aktif</span></div>'
                f'<a class="stat" href="/?tab=apk">{icon("box")}<b>{len(builds)}</b><span>APK dibuat &rsaquo;</span></a></div>'
                f'<section class="card"><h2>{icon("users")}Pengguna terbaru</h2>{recent or empty}'
                '<a class="link" href="/?tab=users"><span>Lihat semua pengguna</span><span>&rsaquo;</span></a></section>')
    elif tab == "apk":
        if uid:
            builds = [b for b in builds if b["uid"] == uid]
            today_count = sum(time.strftime("%d-%m-%Y", time.localtime(b["time"])) == today for b in builds)
        ready = downloads(history())
        rows = "".join(apk_row(b, data, uid, repr(b["time"]) in ready) for b in builds[::-1][:50])
        name = data.get(uid) or "Tanpa nama"
        person = (f'<section class="card"><div class="user solo"><div class="ava">{html.escape(name[0].upper())}</div>'
                  f'<div class="who"><b>{html.escape(name)}</b><small>ID {uid}</small></div></div>'
                  '<a class="link" href="/?tab=users"><span>&lsaquo; Kembali ke Pengguna</span></a></section>') if uid else ""
        if uid in data:
            person += time_card(uid)
        body = (person + f'<div class="stats"><div class="stat">{icon("box")}<b>{len(builds)}</b><span>Total APK</span></div>'
                f'<div class="stat">{icon("ok")}<b>{today_count}</b><span>Hari ini</span></div></div>'
                f'<section class="card"><h2>{icon("box")}Riwayat APK</h2>'
                f'{rows or '<p class="empty">Belum ada APK yang dibuat</p>'}'
                f'{delete_form("uid:" + uid if uid else "all", " all", "Hapus semua riwayat", uid) if builds else ""}</section>')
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
                + '<div class="two">'
                + field("Masa aktif", "clock", 'name="amount" inputmode="numeric" pattern="[0-9]{1,4}" value="30"')
                + unit_select(permanent=True) + '</div>'
                + f'<button>{icon("ok")}Beri akses</button></form>')
    elif tab == "bot":  # tersembunyi: dibuka lewat ikon di kiri atas
        body = (f'<form class="card" id="bot" method="post" action="/settings"><h2>{icon("shield")}Pengaturan bot</h2>'
                + field("Token bot", "id", 'name="token" autocomplete="off" autocapitalize="off" spellcheck="false" readonly placeholder="Masukkan token..." '
                        f'value="{html.escape(SETTINGS.masked())}"')
                + field("ID Telegram pemilik", "user", 'name="owner" inputmode="numeric" pattern="[0-9]{5,15}" required readonly placeholder="Masukkan ID..." '
                        f'value="{html.escape(SETTINGS.owner())}"')
                + f'<input type="hidden" name="from" value="{came}">'
                + f'<button type="button" id="ubah">{icon("ok")}<span>Edit Perubahan</span></button></form>')
    else:
        info = [("Peran", "Administrator"), ("Alamat panel", f"localhost:{PORT}"),
                ("Jangkauan", "Hanya HP ini"), ("Berkas data", str(FILE))]
        rows = "".join(f'<div class="info"><span>{k}</span><b>{html.escape(v)}</b></div>' for k, v in info)
        body = f'<section class="card"><h2>{icon("shield")}Informasi panel</h2>{rows}</section>'
    links = "".join(
        f'<a href="/?tab={key}"' + (' aria-current="page"' if key == tab or (uid and key == "users") else "") + f'>{icon(ico)}{label}</a>'
        for key, (label, ico) in TABS.items())
    # Di halaman pengaturan, ikon dan tombol X kembali ke tab asal
    back, hint, corner = f"/?tab=bot&from={tab}", "Pengaturan bot", '<span class="pill"><i></i>Aktif</span>'
    if tab == "bot":
        back, hint = f"/?tab={came}", "Kembali"
        corner = (f'<a class="close" href="{back}" aria-label="Tutup"><svg viewBox="0 0 24 24" aria-hidden="true">'
                  '<path d="M6 6l12 12M18 6L6 18"/></svg></a>')
    return page(
        f'<header><a class="logo" href="{back}" aria-label="{hint}">{icon("shield")}</a><div><h1>{TABS[tab][0] if tab in TABS else "Detail Pengguna" if uid else "Riwayat APK" if tab == "apk" else "Pengaturan"}</h1><p>Panel Admin Web2Apk</p></div>'
        f'{corner}</header><div class="bar"></div>'
        f'{note(msg, kind)}{body}<nav aria-label="Menu utama"><div>{links}</div></nav>')


class Admin(BaseHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # browser ditutup sebelum jawaban selesai dikirim, tidak berbahaya

    def log_message(self, *a):
        pass

    def reply(self, body=b"", code=200, to=None):
        self.send_response(code)
        if to:
            self.send_header("Location", to)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def download(self, key):
        path = downloads(history()).get(key)
        if not path:
            return self.reply(code=404)
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/vnd.android.package-archive")
        self.send_header("Content-Disposition", f'attachment; filename="{path.name.split(".", 1)[1]}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if self.host_ok() and u.path == "/apk":
            return self.download(urllib.parse.parse_qs(u.query).get("key", [""])[0])
        if not self.host_ok() or u.path != "/":
            return self.reply(code=404)
        q = urllib.parse.parse_qs(u.query)
        msg = NOTES.get(q.get("ok", [""])[0], "")
        tab = q.get("tab", ["home"])[0]
        self.reply(panel_view(msg, "ok", tab, q.get("from", ["home"])[0],
                              q.get("uid", [""])[0]))

    def change_time(self, uid, q):
        with lock:
            if uid not in users():
                return self.reply(panel_view("Pengguna tidak ditemukan", tab="users"), 404)
            action, done = q.get("do", ""), "time"
            if action == "forever":
                set_expiry(uid, None)
            elif action == "end":
                set_expiry(uid, time.time())
                done = "end"
            else:
                less = action == "sub" or "less" in q
                quick = q.get("less" if less else "quick")
                amount = (seconds(quick, "hari") if quick is not None
                          else seconds(q.get("amount", ""), q.get("unit", "")))
                if not amount:
                    return self.reply(panel_view("Jumlah waktu harus lebih dari 0", tab="apk", uid=uid), 400)
                if not less:
                    extend(uid, amount)
                elif not reduce(uid, amount):
                    return self.reply(panel_view("Tidak ada sisa waktu untuk dikurangi", tab="apk", uid=uid), 400)
                done = "minus" if less else "plus"
        self.reply(code=303, to=f"/?tab=apk&uid={uid}&ok={done}")

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.host_ok() or (origin and origin != "http://" + self.headers["Host"]):
            return self.reply(code=403)
        size = min(int(self.headers.get("Content-Length", 0)), 2000)
        q = {k: v[0].strip() for k, v in urllib.parse.parse_qs(self.rfile.read(size).decode()).items()}
        if self.path == "/settings" and SETTINGS:
            with lock:
                error = SETTINGS.apply(q.get("token", ""), q.get("owner", ""))
            came = q.get("from", "")
            came = came if came in TABS else "home"
            if error:
                return self.reply(panel_view(error, tab="bot", came=came), 400)
            return self.reply(code=303, to=f"/?tab=bot&ok=settings&from={came}")
        if self.path == "/history":
            forget(q.get("key", ""))
            back = q.get("uid", "")
            back = f"&uid={back}" if re.fullmatch(r"[0-9]{5,15}", back) else ""
            return self.reply(code=303, to="/?tab=apk&ok=history" + back)
        uid = q.get("id", "")
        if not re.fullmatch(r"[0-9]{5,15}", uid):
            return self.reply(panel_view("ID harus berupa angka", tab="add"), 400)
        if self.path == "/time":
            return self.change_time(uid, q)
        with lock:
            data = users()
            if self.path == "/add":
                unit = q.get("unit", "permanen")
                extra = seconds(q.get("amount", ""), unit)
                if unit != "permanen" and not extra:
                    return self.reply(panel_view("Isi lama masa aktif", tab="add"), 400)
                # waktu disimpan dulu, agar akses tidak sempat terbuka tanpa batas
                set_expiry(uid, None if unit == "permanen" else time.time() + extra)
                data[uid] = q.get("name", "")[:40] or data.get(uid, "")
                save(data)
            elif self.path == "/remove":
                data.pop(uid, None)
                save(data)
                set_expiry(uid, None)
            else:
                return self.reply(code=404)
        self.reply(code=303, to="/?tab=users&ok=" + self.path[1:])


def start():
    global PORT
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Admin)
    PORT = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"  Panel admin: http://localhost:{PORT}")
