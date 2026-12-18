#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت تليجرام بأرقام مؤقتة مجانية
مصدر الأرقام: onlinesim.io/api/getFreeList (مجاني ومن غير أي مفتاح)
يشغّل على Render: صفحة صحة على PORT + البوت في الخلفية
"""

import concurrent.futures
import json
import threading
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
if not TOKEN:
    try:
        with open(os.path.expanduser("~/token.txt"), "r", encoding="utf-8") as f:
            TOKEN = f.read().strip()
    except Exception:
        TOKEN = ""

if not TOKEN:
    print("مفيش توكن. حطه في TELEGRAM_BOT_TOKEN أو في ~/token.txt أو جوه الملف.", flush=True)
    sys.exit(1)

TG = "https://api.telegram.org/bot" + TOKEN + "/"
OS_API = "https://onlinesim.io/api/getFreeList"


def tg(method, data=None, timeout=60):
    params = {"t": str(int(time.time() * 1000))}
    for k, v in (data or {}).items():
        if isinstance(v, (dict, list)):
            params[k] = json.dumps(v, ensure_ascii=False)
        else:
            params[k] = v
    url = TG + method + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "smm-bot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        if "message is not modified" in detail:
            return {"ok": True}
        raise Exception("HTTP " + str(e.code) + " " + detail)


def free_list(country=None, number=None, page=1):
    params = {"lang": "en", "page": page}
    if country is not None:
        params["country"] = country
    if number:
        params["number"] = number
    url = OS_API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def keyboard(rows):
    return {"inline_keyboard": rows}


def btn(text, data):
    return {"text": text, "callback_data": data}


ISO = {
    "united_kingdom": "GB", "usa": "US", "netherlands": "NL", "belgium": "BE",
    "france": "FR", "spain": "ES", "hungary": "HU", "austria": "AT",
    "denmark": "DK", "germany": "DE", "colombia": "CO", "ireland": "IE",
    "moldova": "MD", "croatia": "HR", "czech": "CZ", "hongkong": "HK",
    "estonia": "EE", "portugal": "PT", "sweden": "SE", "switzerland": "CH",
    "cyprus": "CY", "italy": "IT", "brazil": "BR", "poland": "PL",
    "lithuania": "LT", "latvia": "LV", "finland": "FI", "norway": "NO",
    "ukraine": "UA", "israel": "IL", "turkey": "TR", "india": "IN",
    "canada": "CA", "australia": "AU",
}


def flag(slug):
    code = ISO.get(slug or "")
    if not code:
        return ""
    return chr(0x1F1E6 + ord(code[0]) - 65) + chr(0x1F1E6 + ord(code[1]) - 65)


def countries_kb():
    data = free_list()
    countries = data.get("countries", [])
    rows = []
    row = []
    for c in countries:
        label = (flag(c.get("country_original")) + " " + c["country_text"]).strip()
        row.append(btn(label, "c:" + str(c["country"])))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([btn("⬅️ الأقسام", "m")])
    return keyboard(rows)


def main_menu_kb():
    return keyboard([
        [btn("📱 سوشيال ميديا", "sec:social")],
        [btn("🌍 كل الدول", "sec:all")],
    ])


SECTIONS = {
    "social": "اختار التطبيق:",
    "all": "🌍 كل الدول — اختار الدولة:",
}

SERVICES = [
    ("wa", "واتساب", ["whatsapp", "واتساب"]),
    ("tg", "تيليجرام", ["telegram", "تيليجرام"]),
    ("fb", "فيسبوك", ["facebook", "فيسبوك"]),
    ("ig", "إنستجرام", ["instagram", "انستجرام", "إنستجرام", "انستقرام"]),
    ("tt", "تيك توك", ["tiktok", "تيك توك", "抖音"]),
    ("gg", "جوجل", ["google", "جوجل"]),
    ("x", "إكس", ["twitter", "tweet"]),
    ("dc", "ديسكورد", ["discord"]),
    ("sc", "سناب شات", ["snapchat"]),
    ("ap", "أبل", ["apple", "icloud"]),
    ("yt", "يوتيوب", ["youtube"]),
    ("am", "أمازون", ["amazon"]),
]
SERVICE_MAP = {k: (label, kws) for k, label, kws in SERVICES}


def services_kb():
    rows = []
    row = []
    for k, label, _ in SERVICES:
        row.append(btn(label, "sv:" + k))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([btn("⬅️ الأقسام", "m")])
    return keyboard(rows)


def matches(m, kws):
    t = ((m.get("text") or "") + " " + (m.get("in_number") or "")).lower()
    return any(k.lower() in t for k in kws)


DB = {"items": [], "t": 0}
DB_LOCK = threading.Lock()


def _load_number(args):
    c, num, info, kws = args
    try:
        dd = free_list(country=c, number=num)
        msgs = dd.get("messages", {}).get("data", [])
    except Exception:
        return None
    mine = [m for m in msgs if str(m.get("my_number")) == str(num)]
    if not mine:
        return None
    return {
        "country": c,
        "number": num,
        "full": info.get("full_number", num),
        "when": mine[0].get("data_humans") or "",
        "msgs": [
            {
                "code": m.get("code"),
                "text": (m.get("text") or "").strip().replace("\n", " "),
                "when": m.get("data_humans") or "",
            }
            for m in mine[:10]
        ],
    }


def refresh_db():
    t0 = time.time()
    try:
        countries = [c["country"] for c in free_list().get("countries", [])]
    except Exception:
        return

    def get_country(c):
        try:
            return c, free_list(country=c).get("numbers", {})
        except Exception:
            return c, {}

    jobs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        for c, numbers in ex.map(get_country, countries):
            for num, info in numbers.items():
                jobs.append((c, num, info, None))
        results = list(ex.map(_load_number, jobs))
    items = [r for r in results if r]
    with DB_LOCK:
        DB["items"] = items
        DB["t"] = time.time()
    print("تحديث:", len(items), "رقم في", round(time.time() - t0, 1), "ثانية", flush=True)


def db_worker():
    while True:
        refresh_db()
        time.sleep(45)


def get_db():
    with DB_LOCK:
        return list(DB["items"]), DB["t"]


def scan_service(key):
    label, kws = SERVICE_MAP[key]
    items, t = get_db()
    out = []
    for it in items:
        hits = [m for m in it["msgs"] if matches({"text": m["text"]}, kws)]
        if hits:
            out.append({
                "country": it["country"],
                "number": it["number"],
                "full": it["full"],
                "when": hits[0]["when"] or it["when"],
                "count": len(hits),
                "msgs": hits,
            })
    out.sort(key=lambda r: -r["count"])
    return out


def numbers_kb(country):
    data = free_list(country=country)
    numbers = data.get("numbers", {})
    rows = []
    for num in numbers:
        info = numbers[num]
        label = "+" + str(info.get("full_number", num)) + " · " + str(info.get("data_humans", ""))
        rows.append([btn(label, "n:" + str(country) + ":" + str(num))])
    rows.append([btn("⬅️ الدول", "l")])
    return keyboard(rows), numbers


def messages_text(country, number, key=None):
    data = free_list(country=country, number=number)
    msgs = data.get("messages", {}).get("data", [])
    mine = [m for m in msgs if str(m.get("my_number")) == str(number)]
    if key and key in SERVICE_MAP:
        kws = SERVICE_MAP[key][1]
        mine = [m for m in mine if matches(m, kws)]
    info = data.get("numbers", {}).get(number, {})
    full = info.get("full_number", number)
    lines = ["📱 الرقم: +" + str(full), ""]
    if not mine:
        lines.append("لسه مفيش رسايل على الرقم ده. استنّى شوية واضغط تحديث.")
    else:
        lines.append("آخر الرسايل:")
        for m in mine[:10]:
            code = m.get("code")
            text = (m.get("text") or "").strip().replace("\n", " ")
            if len(text) > 120:
                text = text[:120] + "…"
            when = m.get("data_humans") or ""
            head = ("🔑 الكود: " + str(code) + "\n") if code else ""
            lines.append(head + "• " + text + ("  (" + when + ")" if when else ""))
    if key:
        kb = keyboard([
            [btn("🔄 تحديث", "rn:" + str(key) + ":" + str(country) + ":" + str(number))],
            [btn("⬅️ التطبيقات", "sv:" + str(key))],
        ])
    else:
        kb = keyboard([
            [btn("🔄 تحديث", "r:" + str(country) + ":" + str(number))],
            [btn("⬅️ رجوع", "c:" + str(country))],
        ])
    return "\n".join(lines), kb


def handle(update):
    msg = update.get("message")
    cb = update.get("callback_query")

    if msg:
        chat_id = msg["chat"]["id"]
        text = (msg.get("text") or "").strip()
        if text in ("/start", "/help", "start"):
            welcome = (
                "أهلاً 👋\n"
                "ده بوت أرقام مؤقتة مجانية.\n"
                "اختار القسم، وبعده الدولة، وهات الرقم واستنى الكود."
            )
            tg("sendMessage", {"chat_id": chat_id, "text": welcome, "reply_markup": main_menu_kb()})
        else:
            tg("sendMessage", {"chat_id": chat_id, "text": "اكتب /start للبداية."})
        return

    if cb:
        cid = cb["id"]
        chat_id = cb["message"]["chat"]["id"]
        data = cb.get("data", "")
        try:
            tg("answerCallbackQuery", {"callback_query_id": cid})
        except Exception:
            pass

        if data == "l" or data == "m":
            tg("editMessageText", {
                "chat_id": chat_id,
                "message_id": cb["message"]["message_id"],
                "text": "اختار القسم:",
                "reply_markup": main_menu_kb(),
            })
            return

        if data.startswith("sec:"):
            sec = data.split(":", 1)[1]
            if sec == "social":
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "text": "📱 سوشيال ميديا — اختار التطبيق:",
                    "reply_markup": services_kb(),
                })
            else:
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "text": SECTIONS.get(sec, "اختار الدولة:"),
                    "reply_markup": countries_kb(),
                })
            return

        if data.startswith("sv:"):
            key = data.split(":", 1)[1]
            if key not in SERVICE_MAP:
                return
            label = SERVICE_MAP[key][0]
            mid = cb["message"]["message_id"]
            items_now, _ = get_db()
            if not items_now:
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": mid,
                    "text": "⏳ لسه بيجمع البيانات أول مرة… استنى نص دقيقة وتاني مرة هيرد فورًا.",
                    "reply_markup": keyboard([[btn("🔄 إعادة المحاولة", "sv:" + key)], [btn("⬅️ التطبيقات", "m")]]),
                })
                return
            found = scan_service(key)
            if not found:
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": mid,
                    "text": "مفيش أرقام عليها رسايل " + label + " دلوقتي. جرّب تاني بعد شوية.",
                    "reply_markup": keyboard([
                        [btn("🔄 إعادة البحث", "sv:" + key)],
                        [btn("⬅️ التطبيقات", "m")],
                    ]),
                })
                return
            rows = []
            for it in found[:30]:
                lab = "+" + str(it["full"]) + " · " + label + (" · " + str(it["when"]) if it["when"] else "")
                rows.append([btn(lab, "sn:" + key + ":" + str(it["country"]) + ":" + str(it["number"]))])
            rows.append([btn("🔄 إعادة البحث", "sv:" + key)])
            rows.append([btn("⬅️ التطبيقات", "m")])
            tg("editMessageText", {
                "chat_id": chat_id,
                "message_id": mid,
                "text": "أرقام عليها رسايل " + label + " حديثة (" + str(len(found)) + "):",
                "reply_markup": keyboard(rows),
            })
            return

        parts = data.split(":")
        if parts[0] in ("sn", "rn") and len(parts) == 4:
            key, country, number = parts[1], parts[2], parts[3]
            text, kb = messages_text(country, number, key)
            tg("editMessageText", {
                "chat_id": chat_id,
                "message_id": cb["message"]["message_id"],
                "text": text,
                "reply_markup": kb,
            })
            return

        if parts[0] == "c" and len(parts) == 2:
            country = parts[1]
            kb, numbers = numbers_kb(country)
            if not numbers:
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "text": "مفيش أرقام متاحة للدولة دي دلوقتي، اختار دولة تانية.",
                    "reply_markup": keyboard([[btn("⬅️ الدول", "l")]]),
                })
            else:
                tg("editMessageText", {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "text": "اختار رقم من القائمة:",
                    "reply_markup": kb,
                })
            return

        if parts[0] in ("n", "r") and len(parts) == 3:
            country, number = parts[1], parts[2]
            text, kb = messages_text(country, number)
            tg("editMessageText", {
                "chat_id": chat_id,
                "message_id": cb["message"]["message_id"],
                "text": text,
                "reply_markup": kb,
            })
            return
        return


def start_health_server():
    try:
        from http.server import BaseHTTPRequestHandler, HTTPServer
    except Exception:
        return
    port = int(os.environ.get("PORT", "8080"))

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *a):
            pass

    try:
        HTTPServer(("0.0.0.0", port), H).serve_forever()
    except Exception as e:
        print("health:", e, flush=True)


def main():
    print("البوت شغال…", flush=True)
    threading.Thread(target=start_health_server, daemon=True).start()
    threading.Thread(target=db_worker, daemon=True).start()
    try:
        me = tg("getMe")
        print("البوت:", me.get("result", {}).get("username"), flush=True)
    except Exception as e:
        print("مشكلة في التوكن:", e, flush=True)
    offset = 0
    while True:
        try:
            res = tg("getUpdates", {"offset": offset, "timeout": 20}, timeout=40)
            ups = res.get("result", [])
            for upd in ups:
                offset = upd["update_id"] + 1
                try:
                    handle(upd)
                except Exception as e:
                    print("خطأ في معالجة رسالة:", e, flush=True)
        except Exception as e:
            print("خطأ:", e, flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()
