"""
Fase 7a — Coleta periódica do timewall para estudo (somente leitura, local)

Cada rodada abre o timewall com a sessão salva, percorre as páginas abaixo sem
clicar em nada e grava um snapshot em artifacts/collect/runs/<data_hora>.json:

- /featured: bloco de click (Campaign ID, título, recompensa, duração), carrosséis,
  notificações de crédito e scripts do Verisoul;
- /surveys: cada card (posição, id, tipo, recompensa, duração, top pick/BEST, domínio do provedor);
- /clicks: presença e modo do Turnstile e texto da página (a lista exige o Turnstile e fica de fora);
- /bonus-clicks: regra e progresso do bônus;
- /history e /tasks/submissions: tabelas (seus ganhos e envios, só local);
- /daily-streak, /ladder, /vip, /termsofservice, /privacypolicy: texto completo em
  artifacts/collect/pages/ e as linhas sobre automação/estorno/banimento no snapshot.

Nada é clicado, preenchido ou resolvido. Tokens, ids de usuário, e-mails e links
completos são removidos antes de gravar. artifacts/collect/ fica fora do git.

Uso:
  python tests/collect_timewall.py             # uma rodada
  python tests/collect_timewall.py --every 60  # uma rodada a cada 60 min (Ctrl+C para parar)
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import ARTIFACTS_DIR, SELECTORS, TIMEWALL_DOMAIN, TIMEWALL_URL
from tests.helpers.session import close_context, open_context, session_expired
from tests.helpers.timewall import (
    classify_defenses, goto_section, network_collector, short_error, wait_featured,
    wait_timewall_frame,
)
from tests.test_iframe_exploration import CONTENT_READY_JS, OFFERS_JS

COLLECT_DIR = os.path.join(ARTIFACTS_DIR, "collect")
RUNS_DIR = os.path.join(COLLECT_DIR, "runs")
PAGES_DIR = os.path.join(COLLECT_DIR, "pages")

TABLE_PAGES = ["/history", "/tasks/submissions"]
TEXT_PAGES = ["/daily-streak", "/ladder", "/vip", "/termsofservice", "/privacypolicy"]
POLICY_RE = re.compile(
    r"\b(bot|bots|automat\w*|script\w*|macro\w*|vpn|proxy|proxies|emulat\w*|fraud\w*|"
    r"chargeback\w*|revers\w*|ban|banned|terminat\w*|suspend\w*|multiple accounts?|cheat\w*)\b",
    re.I,
)

# --- JS de leitura (sem interação) -------------------------------------------------

MAIN_TEXT_JS = """(max) => {
  const main = document.querySelector("#sc-page-content, .sc-page-content, main") || document.body;
  return (main.innerText || "").trim().slice(0, max);
}"""

FEATURED_EXTRA_JS = """() => {
  const notes = [...document.querySelectorAll("li")]
    .map(li => (li.innerText || "").trim())
    .filter(t => /credited|RLT/i.test(t) && t.length < 300);
  const verisoul = [...document.querySelectorAll("script[src]")]
    .filter(s => s.hasAttribute("data-verisoul-bhve") || /verisoul|bhve/i.test(s.src))
    .map(s => ({ src: s.src.split("?")[0],
                 attrs: [...s.attributes].map(a => a.name).filter(n => n !== "src") }));
  return { notifications: [...new Set(notes)].slice(0, 30), verisoul_scripts: verisoul };
}"""

SURVEYS_JS = """() => {
  const txt = (el, sel) => { const e = el.querySelector(sel); return e ? e.innerText.trim() : null; };
  return [...document.querySelectorAll(".featured-survey-card")].map((el, i) => {
    const a = el.querySelector("a.StartSurvey");
    let provider = null;
    try { provider = a && a.dataset.link ? new URL(a.dataset.link).host : null; } catch (e) {}
    return {
      position: i + 1,
      task_id: a ? a.dataset.task || null : null,
      type: a ? a.dataset.type || null : null,
      reward: txt(el, ".featured-survey-card-points-value"),
      time: txt(el, ".featured-survey-card-time"),
      top_pick: el.classList.contains("top-pick"),
      best_badge: !!el.querySelector(".best-badge"),
      provider,
      visible: !!(el.offsetWidth || el.offsetHeight),
    };
  });
}"""

TABLES_JS = """(maxRows) => [...document.querySelectorAll("table")].map(t => ({
  classes: String(t.className || ""),
  headers: [...t.querySelectorAll("thead th")].map(th => th.innerText.trim()),
  rows: [...t.querySelectorAll("tbody tr")].slice(0, maxRows)
          .map(tr => [...tr.querySelectorAll("td")].map(td => td.innerText.trim())),
  total_rows: t.querySelectorAll("tbody tr").length,
}))"""

# --- limpeza antes de gravar -------------------------------------------------------

_SCRUB = [
    (re.compile(r"(User\s*Id:?\s*)\d+", re.I), r"\1<id>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(r"(https?://[^\s?\"']+)\?[^\s\"']*"), r"\1"),
    (re.compile(r"\b[A-Za-z0-9_\-=]{40,}\b"), "<redacted>"),
]


def scrub(obj):
    if isinstance(obj, str):
        for rx, rep in _SCRUB:
            obj = rx.sub(rep, obj)
        return obj
    if isinstance(obj, list):
        return [scrub(x) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    return obj


def minutes(text):
    m = re.search(r"(\d+)\s*min", text or "", re.I)
    return int(m.group(1)) if m else None


def number(text):
    m = re.search(r"[\d.]+", text or "")
    return float(m.group(0)) if m else None


# --- coleta por página -------------------------------------------------------------

def collect_featured(page, frame):
    try:
        frame.wait_for_function(CONTENT_READY_JS, timeout=20000)
    except Exception:
        pass
    dom = frame.evaluate(OFFERS_JS, SELECTORS)
    extra = frame.evaluate(FEATURED_EXTRA_JS)
    return {"click": dom["click"], "carousels": dom["carousels"], **extra}


def collect_surveys(frame):
    cards = frame.evaluate(SURVEYS_JS)
    for c in cards:
        c["reward_rlt"] = number(c["reward"])
        c["minutes"] = minutes(c["time"])
        c["rlt_per_min"] = (round(c["reward_rlt"] / c["minutes"], 4)
                            if c["reward_rlt"] and c["minutes"] else None)
    return {"count": len(cards), "cards": cards}


def collect_clicks(page, frame):
    """Só observa o Turnstile e o texto; não interage com o widget nem com anúncios."""
    # O widget pode demorar a montar; espera até 10 s pelo frame ou pelo campo de resposta
    for _ in range(10):
        if any("challenges.cloudflare.com" in (f.url or "") for f in page.frames) or frame.evaluate(
                "() => !!document.querySelector('[name=\"cf-turnstile-response\"]')"):
            break
        page.wait_for_timeout(1000)
    response_fields = frame.evaluate(
        "() => document.querySelectorAll('[name=\"cf-turnstile-response\"]').length")
    widgets = []
    for f in page.frames:
        if "challenges.cloudflare.com" in (f.url or ""):
            box = None
            try:
                box = f.frame_element().bounding_box()
            except Exception:
                pass
            w, h = (round(box["width"]), round(box["height"])) if box else (0, 0)
            widgets.append({"width": w, "height": h,
                            "mode": "visível" if w > 50 and h > 30 else "invisível/automático"})
    no_ads = frame.evaluate(
        "() => { const e = document.querySelector('.clicks-not-available');"
        " return !!e && !!(e.offsetWidth || e.offsetHeight); }")
    return {"turnstile_present": bool(widgets) or response_fields > 0, "turnstile_widgets": widgets,
            "turnstile_response_fields": response_fields,
            "no_ads_visible": no_ads, "text": frame.evaluate(MAIN_TEXT_JS, 3000)}


def collect_bonus(frame):
    text = frame.evaluate(MAIN_TEXT_JS, 3000)
    # Progresso: "0.02\n/ 0.16\n12%" (linhas próprias); regras: no parágrafo explicativo
    prog = re.search(r"^\s*([\d.]+)\s*\n\s*/\s*([\d.]+)\s*\n\s*(\d+(?:\.\d+)?)\s*%", text, re.M)
    rule = lambda rx: (lambda m: float(m.group(1)) if m else None)(re.search(rx, text, re.I))
    return {"earned": float(prog.group(1)) if prog else None,
            "required": float(prog.group(2)) if prog else None,
            "progress_pct": float(prog.group(3)) if prog else None,
            "every_hours": rule(r"every\s+(\d+)\s*hours?"),
            "bonus_rate_pct": rule(r"([\d.]+)%\s*bonus"),
            "min_bonus_rlt": rule(r"minimum of\s*([\d.]+)\s*RLT"),
            "max_bonus_rlt": rule(r"maximum of\s*([\d.]+)\s*RLT"),
            "text": text}


def collect_tables(frame):
    return {"tables": frame.evaluate(TABLES_JS, 300), "text": frame.evaluate(MAIN_TEXT_JS, 2000)}


def collect_text_page(frame, name):
    text = scrub(frame.evaluate(MAIN_TEXT_JS, 200000))
    with open(os.path.join(PAGES_DIR, f"{name}.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    lines = [ln.strip() for ln in re.split(r"\n+|(?<=[.!?])\s+", text) if POLICY_RE.search(ln)]
    return {"sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "chars": len(text),
            "policy_lines": lines[:60]}


def run_once():
    for d in (RUNS_DIR, PAGES_DIR):
        os.makedirs(d, exist_ok=True)
    started = datetime.now()
    snapshot = {"collected_at": started.isoformat(timespec="seconds"), "pages": {}, "errors": {}}
    network, on_response = network_collector()

    with sync_playwright() as p:
        browser, context, page = open_context(p, record=False)
        page.on("response", on_response)
        session_ok = False
        try:
            page.goto(TIMEWALL_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(5000)
            if session_expired(page):
                print("[ERRO] Sessão expirada. Rode tests/test_timewall_with_session.py.")
                return None
            session_ok = True
            frame = wait_timewall_frame(page)
            if frame is None:
                print(f"[ERRO] Nenhum frame de {TIMEWALL_DOMAIN}.")
                return None
            wait_featured(frame)

            steps = [("/featured", lambda: collect_featured(page, frame)),
                     ("/surveys", lambda: collect_surveys(frame)),
                     ("/clicks", lambda: collect_clicks(page, frame)),
                     ("/bonus-clicks", lambda: collect_bonus(frame))]
            steps += [(p_, lambda: collect_tables(frame)) for p_ in TABLE_PAGES]
            steps += [(p_, (lambda n: lambda: collect_text_page(frame, n))(p_.strip("/")))
                      for p_ in TEXT_PAGES]

            for path, fn in steps:
                start = len(network)
                try:
                    if path != "/featured":
                        goto_section(page, frame, path)
                    data = fn()
                    data["defenses"] = sorted(classify_defenses(network[start:]))
                    snapshot["pages"][path] = data
                    print(f"[OK] {path}")
                except Exception as e:
                    snapshot["errors"][path] = short_error(e)
                    print(f"[ERRO] {path}: {short_error(e)}")
        finally:
            close_context(browser, context, save_state=session_ok)

    snapshot["defenses"] = classify_defenses(network)
    snapshot = scrub(snapshot)
    out = os.path.join(RUNS_DIR, started.strftime("%Y%m%d_%H%M%S") + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
    s = snapshot["pages"].get("/surveys", {})
    c = snapshot["pages"].get("/clicks", {})
    print(f"[INFO] surveys={s.get('count')} | turnstile={c.get('turnstile_present')} "
          f"| erros={len(snapshot['errors'])} | salvo em: {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Coleta somente leitura do timewall")
    ap.add_argument("--every", type=int, default=0, help="repetir a cada N minutos (mínimo 30)")
    args = ap.parse_args()
    if not args.every:
        run_once()
        return
    every = max(args.every, 30)  # baixa frequência: não sobrecarregar o site
    while True:
        run_once()
        print(f"[INFO] Próxima rodada em {every} min (Ctrl+C para parar).")
        time.sleep(every * 60)


if __name__ == "__main__":
    main()
