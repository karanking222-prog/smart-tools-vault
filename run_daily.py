import os
import json
import re
import time
from datetime import datetime, timezone
import requests
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
GUMROAD_URL = os.environ.get("GUMROAD_URL", "").strip()

SLASH = chr(47)
COLON = chr(58)
DOT = chr(46)

def host(*labels):
    return DOT.join(labels)

def make_url(domain, *parts):
    clean_domain = domain.replace("https" + COLON + SLASH + SLASH, "")
    if parts:
        return "https" + COLON + SLASH + SLASH + clean_domain + SLASH + SLASH.join(parts)
    return "https" + COLON + SLASH + SLASH + clean_domain

SITE_BASE = make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault")

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def call_ai(prompt):
    gem_host = host("generativelanguage", "googleapis", "com")
    groq_host = host("api", "groq", "com")

    if GEMINI_API_KEY:
        for model in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                endpoint = make_url(gem_host, "v1beta", "models", f"{model}:generateContent?key={GEMINI_API_KEY}")
                r = requests.post(endpoint, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=45)
                if r.status_code == 200:
                    data = r.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
                else:
                    print(f"Gemini {model} status:", r.status_code, r.text[:200])
            except Exception as e:
                print("Gemini error:", e)
    if GROQ_API_KEY:
        try:
            headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
            models_r = requests.get(make_url(groq_host, "openai", "v1", "models"), headers=headers, timeout=20)
            model_id = "llama-3.3-70b-versatile"
            if models_r.status_code == 200:
                for m in models_r.json().get("data", []):
                    if "llama" in m["id"] and "guard" not in m["id"]:
                        model_id = m["id"]
                        break
            r = requests.post(make_url(groq_host, "openai", "v1", "chat", "completions"), headers=headers, json={"model": model_id, "messages": [{"role": "user", "content": prompt}], "temperature": 0.6}, timeout=45)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
            else:
                print("Groq status:", r.status_code, r.text[:200])
        except Exception as e:
            print("Groq error:", e)
    raise RuntimeError("All AI providers failed.")

def extract_json(raw):
    raw = raw.strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if m:
        return json.loads(m.group(0))
    return json.loads(raw)

def build_xlsx(filepath, spec):
    wb = Workbook()
    ws = wb.active
    ws.title = spec.get("sheet_name", "Calculator_Tracker")[:30]
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=12)

    ws["A1"] = spec["title"]
    ws["A1"].font = Font(bold=True, size=14, color="0F172A")
    ws["A2"] = spec["subtitle"]
    ws["A2"].font = Font(italic=True, size=10, color="475569")

    headers = spec.get("headers", ["Item", "Input", "Output"])
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    rows = spec.get("rows", [])
    for r_offset, row_vals in enumerate(rows):
        for c_idx, val in enumerate(row_vals, start=1):
            ws.cell(row=5 + r_offset, column=c_idx, value=val)

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 6, 40)

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    wb.save(filepath)

def build_html(spec):
    gumroad = GUMROAD_URL or SITE_BASE
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{spec['title']} | Smart Desk Tools</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background:#f8fafc; color:#0f172a; margin:0; padding:24px; }}
  .card {{ max-width:640px; margin:0 auto; background:#fff; border-radius:14px; padding:28px; box-shadow:0 4px 20px rgba(0,0,0,0.06); }}
  h1 {{ font-size:1.55rem; margin-top:0; color:#0f172a; }}
  p.sub {{ color:#475569; margin-bottom:22px; }}
  label {{ display:block; font-weight:600; margin:12px 0 6px; font-size:0.95rem; }}
  input {{ width:100%; padding:10px 12px; border:1px solid #cbd5e1; border-radius:8px; font-size:1rem; box-sizing:border-box; }}
  button {{ width:100%; margin-top:18px; padding:12px; background:#2563eb; color:#fff; border:none; border-radius:8px; font-size:1rem; font-weight:600; cursor:pointer; }}
  button:hover {{ background:#1d4ed8; }}
  .result {{ margin-top:20px; padding:16px; background:#eff6ff; border-left:4px solid #2563eb; border-radius:8px; font-size:1.05rem; font-weight:600; display:none; }}
  .cta {{ margin-top:26px; padding:20px; background:#0f172a; color:#f8fafc; border-radius:12px; text-align:center; }}
  .cta a {{ display:inline-block; margin-top:12px; padding:12px 20px; background:#22c55e; color:#052e16; font-weight:700; text-decoration:none; border-radius:8px; }}
  .nav {{ max-width:640px; margin:0 auto 14px; font-size:0.9rem; }}
  .nav a {{ color:#2563eb; text-decoration:none; font-weight:600; }}
</style>
</head>
<body>
<div class="nav"><a href="..{SLASH}index.html">&larr; All Smart Desk Tools &amp; Templates</a></div>
<div class="card">
  <h1>{spec['title']}</h1>
  <p class="sub">{spec['subtitle']}</p>
  {spec['html_inputs']}
  <button onclick="runCalc()">Calculate Now</button>
  <div id="res" class="result"></div>
  <div class="cta">
    <div><strong>Want the Matching Excel Spreadsheet Template?</strong></div>
    <div style="font-size:0.92rem; color:#cbd5e1; margin-top:6px;">Download the editable .xlsx tracker + full Smart Desk Vault (Pay What You Want — £0 / $0+)</div>
    <a href="{gumroad}" target="_blank">Get the Excel Template &rarr;</a>
  </div>
</div>
<script>
{spec['js_logic']}
</script>
</body>
</html>"""

def main():
    pending = load_json("pending_post.json", {})
    if pending.get("status") == "pending":
        print("A tool is already pending approval. Skipping generation.")
        return

    history = load_json("history.json", {"tools": []})
    used_titles = [t["title"] for t in history.get("tools", [])]

    prompt = f"""You are a senior UK & European freelance finance & remote-work tool builder.
Create ONE brand-new single-purpose micro-calculator AND a matching Excel spreadsheet template for UK/EU freelancers, contractors, or remote workers (use GBP £ or EUR €).
Do NOT repeat any of these already-built tools: {used_titles}.

Return ONLY valid JSON with these exact keys:
{{
  "slug": "short-kebab-case-slug",
  "title": "Clear UK/EU Calculator Title",
  "subtitle": "One crisp sentence explaining what this calculates for UK/EU remote workers.",
  "html_inputs": "<label for='a'>Input A</label><input id='a' type='number' value='100'>",
  "js_logic": "function runCalc() {{ const a = parseFloat(document.getElementById('a').value)||0; const out = document.getElementById('res'); out.style.display='block'; out.innerHTML = 'Result: ' + a; }}",
  "sheet_name": "Tracker",
  "headers": ["Category", "Amount", "Formula"],
  "rows": [
    ["Sample Row 1", 1000, "=B5*0.20"],
    ["Sample Row 2", 500, "=B6*0.20"],
    ["Total", "=SUM(B5:B6)", "=SUM(C5:C6)"]
  ],
  "promo_hook": "2-sentence punchy Telegram post explaining why UK/EU freelancers need this calculator & matching Excel template."
}}"""

    spec = extract_json(call_ai(prompt))
    slug = re.sub(r"[^a-z0-9\-]", "", spec["slug"].lower()) or f"tool-{int(time.time())}"
    spec["slug"] = slug

    html_rel = f"tools{SLASH}{slug}.html"
    xlsx_rel = f"templates{SLASH}{slug}.xlsx"

    os.makedirs("tools", exist_ok=True)
    with open(html_rel, "w", encoding="utf-8") as f:
        f.write(build_html(spec))

    build_xlsx(xlsx_rel, spec)

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    pending_data = {
        "status": "pending",
        "date": today_str,
        "slug": slug,
        "title": spec["title"],
        "subtitle": spec["subtitle"],
        "promo_hook": spec["promo_hook"],
        "html_path": html_rel,
        "xlsx_path": xlsx_rel,
        "live_url": make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault", "tools", f"{slug}.html"),
        "xlsx_url": make_url(host("karanking222-prog", "github", "io"), "smart-tools-vault", "templates", f"{slug}.xlsx")
    }
    save_json("pending_post.json", pending_data)

    if TG_BOT_TOKEN and TG_CHAT_ID:
        msg = f"NEW SMART DESK TOOL READY FOR APPROVAL\n\nTool: {spec['title']}\nSummary: {spec['subtitle']}\nExcel File: {xlsx_rel}\n\nReply YES to publish live to GitHub Pages, post to your Telegram Channel, and update RSS."
        tg_endpoint = make_url(host("api", "telegram", "org"), f"bot{TG_BOT_TOKEN}", "sendMessage")
        r = requests.post(tg_endpoint, json={"chat_id": TG_CHAT_ID, "text": msg}, timeout=20)
        print("Telegram status:", r.status_code, r.text)

    print("Generated pending tool:", slug)

main()
