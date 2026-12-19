import os, json, re, time, requests
from datetime import datetime, timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
GUMROAD_URL = os.environ.get("GUMROAD_URL", "").strip()

SLASH, COLON, DOT = chr(47), chr(58), chr(46)
def host(*labels): return DOT.join(labels)
def make_url(domain, *parts):
    d = domain.replace("https" + COLON + SLASH + SLASH, "")
    return "https" + COLON + SLASH + SLASH + d + (SLASH + SLASH.join(parts) if parts else "")

SITE_BASE = make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault")

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=2)

def call_ai(prompt):
    gem_host = host("generativelanguage", "googleapis", "com")
    groq_host = host("api", "groq", "com")
    if GEMINI_API_KEY:
        for model in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash"]:
            try:
                ep = make_url(gem_host, "v1beta", "models", f"{model}:generateContent?key={GEMINI_API_KEY}")
                r = requests.post(ep, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.5}}, timeout=45)
                if r.status_code == 200: return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e: print("Gemini err:", e)
    if GROQ_API_KEY:
        try:
            h = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            mr = requests.get(make_url(groq_host, "openai", "v1", "models"), headers=h, timeout=20)
            cands = [m["id"] for m in mr.json().get("data", []) if not any(x in m["id"] for x in ["whisper", "guard", "tts", "embed", "vision"])] if mr.status_code == 200 else []
            for mid in cands[:3]:
                r = requests.post(make_url(groq_host, "openai", "v1", "chat", "completions"), headers=h, json={"model": mid, "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}, "temperature": 0.5}, timeout=45)
                if r.status_code == 200: return r.json()["choices"][0]["message"]["content"]
        except Exception as e: print("Groq err:", e)
    raise RuntimeError("All AI providers failed.")

def extract_json(raw):
    m = re.search(r"\{.*\}", raw.strip(), re.DOTALL)
    return json.loads(m.group(0) if m else raw.strip(), strict=False)

def build_xlsx(filepath, spec):
    wb = Workbook()
    ws = wb.active
    ws.title = spec.get("sheet_name", "Tracker")[:30]
    hf, hfont = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid"), Font(color="FFFFFF", bold=True, size=12)
    ws["A1"] = spec["title"]; ws["A1"].font = Font(bold=True, size=14, color="0F172A")
    ws["A2"] = spec["subtitle"]; ws["A2"].font = Font(italic=True, size=10, color="475569")
    for ci, h in enumerate(spec.get("headers", ["Item", "Input", "Output"]), 1):
        c = ws.cell(row=4, column=ci, value=h); c.fill = hf; c.font = hfont; c.alignment = Alignment(horizontal="center")
    for ro, rv in enumerate(spec.get("rows", [])):
        for ci, val in enumerate(rv, 1): ws.cell(row=5 + ro, column=ci, value=val)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = min(max((len(str(c.value or "")) for c in col), default=12) + 6, 40)
    os.makedirs(os.path.dirname(filepath), exist_ok=True); wb.save(filepath)

def build_html(spec):
    gumroad = GUMROAD_URL or SITE_BASE
    tg_link = make_url(host("t", "me"), "smartdesk_tools")
    return (
        f"<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'>"
        f"<title>{spec['title']} | Smart Desk Tools</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:24px}"
        ".card{max-width:640px;margin:0 auto;background:#fff;border-radius:14px;padding:28px;box-shadow:0 4px 20px rgba(0,0,0,0.06)}"
        "h1{font-size:1.55rem;margin-top:0}p.sub{color:#475569;margin-bottom:22px}label{display:block;font-weight:600;margin:12px 0 6px}"
        "input{width:100%;padding:10px 12px;border:1px solid #cbd5e1;border-radius:8px;font-size:1rem;box-sizing:border-box}"
        "button{width:100%;margin-top:18px;padding:12px;background:#2563eb;color:#fff;border:none;border-radius:8px;font-size:1rem;font-weight:600;cursor:pointer}"
        ".result{margin-top:20px;padding:16px;background:#eff6ff;border-left:4px solid #2563eb;border-radius:8px;font-size:1.05rem;font-weight:600;display:none}"
        ".cta{margin-top:26px;padding:20px;background:#0f172a;color:#f8fafc;border-radius:12px;text-align:center}"
        ".cta a{display:inline-block;margin:10px 6px 0;padding:11px 18px;background:#22c55e;color:#052e16;font-weight:700;text-decoration:none;border-radius:8px}"
        ".cta a.tg{background:#38bdf8;color:#082f49}.nav{max-width:640px;margin:0 auto 14px;font-size:0.9rem}.nav a{color:#2563eb;text-decoration:none;font-weight:600}</style></head><body>"
        f"<div class='nav'><a href='..{SLASH}index.html'>&larr; All Smart Desk Tools &amp; Templates</a></div>"
        f"<div class='card'><h1>{spec['title']}</h1><p class='sub'>{spec['subtitle']}</p>{spec['html_inputs']}"
        "<button onclick='runCalc()'>Calculate Now</button><div id='res' class='result'></div>"
        "<div class='cta'><div><strong>Get the Matching Excel Template &amp; Daily Tools</strong></div>"
        "<div style='font-size:0.92rem;color:#cbd5e1;margin-top:6px'>Download the editable .xlsx tracker (£0 / $0+) or get new UK/EU tools daily in Telegram.</div>"
        f"<a href='{gumroad}' target='_blank'>Download Excel (.xlsx) &rarr;</a>"
        f"<a class='tg' href='{tg_link}' target='_blank'>Join Telegram Channel &rarr;</a></div></div><script>{spec['js_logic']}</script></body></html>"
    )

def main():
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    pending = load_json("pending_post.json", {})
    if pending.get("status") == "pending":
        print("Already pending approval. Waiting patiently for YES.")
        return
    if pending.get("date") == today_str and pending.get("status") == "published":
        print("Already published today.")
        return

    if os.environ.get("CAN_GENERATE", "true").strip().lower() != "true":
        print("Outside IST schedule window.")
        return

    history = load_json("history.json", {"tools": []})
    used_titles = [t["title"] for t in history.get("tools", [])]
    prompt = (
        f"You are a senior UK & European freelance finance & remote-work tool builder. "
        f"Create ONE brand-new single-purpose micro-calculator AND a matching Excel spreadsheet template for UK/EU freelancers, contractors, or remote workers (use GBP £ or EUR €). "
        f"Do NOT repeat any of these already-built tools: {used_titles}. "
        "Keep html_inputs and js_logic single-line strings with no unescaped newlines. "
        "Return ONLY valid JSON with keys: slug, title, subtitle, html_inputs, js_logic (must define function runCalc() that sets #res display='block' and innerHTML), "
        "sheet_name, headers (list of 3 strings), rows (list of 3-4 rows with Excel formulas), promo_hook (2-sentence Telegram post)."
    )

    spec = extract_json(call_ai(prompt))
    slug = re.sub(r"[^a-z0-9\-]", "", spec["slug"].lower()) or f"tool-{int(time.time())}"
    spec["slug"] = slug
    html_rel, xlsx_rel = f"tools{SLASH}{slug}.html", f"templates{SLASH}{slug}.xlsx"
    os.makedirs("tools", exist_ok=True)
    with open(html_rel, "w", encoding="utf-8") as f: f.write(build_html(spec))
    build_xlsx(xlsx_rel, spec)

    prompt_msg_id = 0
    if TG_BOT_TOKEN and TG_CHAT_ID:
        msg = f"NEW SMART DESK TOOL READY FOR APPROVAL\n\nTool: {spec['title']}\nSummary: {spec['subtitle']}\nExcel File: {xlsx_rel}\n\nReply YES to publish live to GitHub Pages, post to your Telegram Channel, and update RSS."
        r = requests.post(make_url(host("api", "telegram", "org"), f"bot{TG_BOT_TOKEN}", "sendMessage"), json={"chat_id": TG_CHAT_ID, "text": msg}, timeout=20)
        if r.status_code == 200: prompt_msg_id = r.json().get("result", {}).get("message_id", 0)

    save_json("pending_post.json", {
        "status": "pending", "date": today_str, "slug": slug, "title": spec["title"],
        "subtitle": spec["subtitle"], "promo_hook": spec["promo_hook"],
        "html_path": html_rel, "xlsx_path": xlsx_rel, "prompt_message_id": prompt_msg_id,
        "live_url": make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault", "tools", f"{slug}.html"),
        "xlsx_url": make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault", "templates", f"{slug}.xlsx")
    })
    print("Generated pending tool:", slug, "prompt_msg_id:", prompt_msg_id)

main()
