import os, json, requests

TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
TG_CHANNEL_ID = os.environ.get("TG_CHANNEL_ID", "").strip()
GUMROAD_URL = os.environ.get("GUMROAD_URL", "").strip()

SLASH, COLON, DOT = chr(47), chr(58), chr(46)
def host(*labels): return DOT.join(labels)
def make_url(domain, *parts):
    d = domain.replace("https" + COLON + SLASH + SLASH, "")
    return "https" + COLON + SLASH + SLASH + d + (SLASH + SLASH.join(parts) if parts else "")

SITE_BASE = make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault")
TG_HOST = host("api", "telegram", "org")

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=2)

def check_yes_approval(prompt_msg_id):
    if not TG_BOT_TOKEN or not TG_CHAT_ID: return False
    r = requests.get(make_url(TG_HOST, f"bot{TG_BOT_TOKEN}", "getUpdates"), timeout=20)
    if r.status_code != 200: return False
    for upd in r.json().get("result", []):
        msg = upd.get("message") or upd.get("edited_message") or {}
        cid = str(msg.get("chat", {}).get("id", ""))
        mid = int(msg.get("message_id", 0))
        txt = (msg.get("text") or "").strip().upper()
        if cid == str(TG_CHAT_ID) and mid > int(prompt_msg_id) and txt in ["YES", "Y", "APPROVE", "OK"]:
            return True
    return False

def rebuild_index_and_rss(tools):
    gumroad = GUMROAD_URL or SITE_BASE
    cards, rss_items = [], []
    for t in reversed(tools):
        cards.append(f"<div class='item'><h3><a href='{t['html_path']}'>{t['title']}</a></h3><p>{t['subtitle']}</p><div class='links'><a class='btn' href='{t['html_path']}'>Open Free Calculator</a><a class='btn-alt' href='{gumroad}' target='_blank'>Download Excel (.xlsx)</a></div></div>")
        rss_items.append(f"<item><title>{t['title']}</title><link>{t['live_url']}</link><description>{t['subtitle']} - Free interactive calculator &amp; Excel template.</description><guid>{t['live_url']}</guid></item>")
    index_html = (
        f"<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'>"
        "<title>Smart Desk Tools &amp; Spreadsheet Vault (UK &amp; Europe)</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:28px 18px}"
        ".wrap{max-width:760px;margin:0 auto}.hero{background:#0f172a;color:#fff;padding:28px;border-radius:14px;margin-bottom:24px}"
        ".hero h1{margin:0 0 8px;font-size:1.75rem}.hero p{margin:0 0 16px;color:#cbd5e1}"
        ".hero a{display:inline-block;background:#22c55e;color:#052e16;font-weight:700;padding:11px 18px;border-radius:8px;text-decoration:none}"
        ".item{background:#fff;padding:20px;border-radius:12px;margin-bottom:14px;box-shadow:0 2px 10px rgba(0,0,0,0.04)}"
        ".item h3{margin:0 0 6px}.item h3 a{color:#0f172a;text-decoration:none}.item p{margin:0 0 14px;color:#475569}"
        ".links a{display:inline-block;padding:8px 14px;border-radius:7px;text-decoration:none;font-size:0.9rem;font-weight:600;margin-right:8px}"
        ".btn{background:#2563eb;color:#fff}.btn-alt{background:#e2e8f0;color:#0f172a}</style></head><body><div class='wrap'>"
        "<div class='hero'><h1>Smart Desk Tools &amp; Spreadsheet Vault</h1>"
        "<p>Free single-purpose calculators &amp; automated Excel templates for UK &amp; European freelancers and remote workers.</p>"
        f"<a href='{gumroad}' target='_blank'>Access Full Excel Template Vault ($0+ / Tip What You Want) &rarr;</a></div>{''.join(cards)}</div></body></html>"
    )
    with open("index.html", "w", encoding="utf-8") as f: f.write(index_html)
    rss_xml = f"<?xml version='1.0' encoding='UTF-8' ?><rss version='2.0'><channel><title>Smart Desk Tools &amp; Spreadsheet Vault</title><link>{SITE_BASE}</link><description>Free UK &amp; EU Freelance Calculators and Excel Templates</description>{''.join(rss_items)}</channel></rss>"
    with open("feed.xml", "w", encoding="utf-8") as f: f.write(rss_xml)

def main():
    pending = load_json("pending_post.json", {})
    if pending.get("status") != "pending":
        print("No pending tool awaiting approval.")
        return
    if not check_yes_approval(pending.get("prompt_message_id", 0)):
        print("Waiting for new YES reply in Telegram.")
        return
    history = load_json("history.json", {"tools": []})
    history["tools"].append(pending)
    save_json("history.json", history)
    rebuild_index_and_rss(history["tools"])
    pending["status"] = "published"
    save_json("pending_post.json", pending)

    gumroad = GUMROAD_URL or SITE_BASE
    tg_send_url = make_url(TG_HOST, f"bot{TG_BOT_TOKEN}", "sendMessage")
    if TG_BOT_TOKEN and TG_CHANNEL_ID:
        channel_post = f"{pending['title']}\n\n{pending['promo_hook']}\n\nTry the Free Calculator:\n{pending['live_url']}\n\nDownload the Matching Excel (.xlsx) Template ($0+):\n{gumroad}"
        requests.post(tg_send_url, json={"chat_id": TG_CHANNEL_ID, "text": channel_post}, timeout=20)
    if TG_BOT_TOKEN and TG_CHAT_ID:
        requests.post(tg_send_url, json={"chat_id": TG_CHAT_ID, "text": f"PUBLISHED LIVE: {pending['title']}\n{pending['live_url']}"}, timeout=20)
    print("Published:", pending["slug"])

main()
