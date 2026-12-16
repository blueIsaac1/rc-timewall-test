"""
Fase 6 — Mapeamento das seções do timewall (somente leitura)

Abre o timewall com a sessão salva e navega o iframe para cada seção, sem clicar.
Por seção grava artifacts/screenshots/timewall_<secao>_mapping.json com:
- títulos, abas/filtros, campos de formulário (nome e tipo, sem valor), tabelas;
- frequência de classes de card/lista e amostra dos primeiros cards (texto curto);
- inventário de botões/links (sem clique) e requisições do timewall.io (sanitizadas).

/clicks e /bonus-clicks são só lidas (quantos anúncios, recompensa, duração, disponibilidade),
como qualquer visitante abrindo a página. Nada é clicado: cada clique é visualização paga
por anunciante, e automação geraria tráfego falso. O fluxo de clique não é analisado.
"""
import json
import os
import re
import sys
from urllib.parse import urlsplit, urlunsplit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import SCREENSHOTS_DIR, TIMEWALL_DOMAIN, TIMEWALL_URL
from tests.helpers.session import close_context, open_context, session_expired
from tests.helpers.timewall import (
    FRAME_WAIT_SECONDS, classify_defenses, list_buttons, network_collector, sanitize_url,
    wait_timewall_frame,
)

SECTIONS = ["/surveys", "/tasks", "/games", "/clicks", "/bonus-clicks"]
SETTLE_MS = 5000
READY_WAIT_MS = 20000
SAMPLE_CARDS = 5

READY_JS = """() => [...document.querySelectorAll("[class*='skeleton'], [class*='loading'], .uk-spinner")]
  .filter(el => el.offsetWidth || el.offsetHeight).length === 0"""

# Estrutura genérica da seção, só leitura (texto, classes, nomes de campo; nenhum valor de input).
SECTION_JS = r"""
({sample}) => {
  const txt = el => (el && el.innerText || "").trim();
  const visible = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  const short = (s, n) => s.length > n ? s.slice(0, n) + "…" : s;
  const main = document.querySelector("#sc-page-content, .sc-page-content, main") || document.body;

  const headings = [...main.querySelectorAll("h1, h2, h3, h4")]
    .filter(visible).map(h => short(txt(h), 80)).filter(Boolean).slice(0, 25);

  const tabs = [...main.querySelectorAll("[role='tab'], .uk-tab > li, .uk-subnav > li, [class*='filter'] button, [class*='filter'] a")]
    .filter(visible).map(t => short(txt(t), 40)).filter(Boolean).slice(0, 40);

  const fields = [...main.querySelectorAll("input, select, textarea")]
    .filter(el => el.type !== "hidden")
    .map(el => ({ tag: el.tagName.toLowerCase(), type: el.type || null, name: el.name || null,
                  id: el.id || null, placeholder: el.placeholder || null,
                  options: el.tagName === "SELECT" ? el.options.length : null, visible: visible(el) }))
    .slice(0, 30);

  const tables = [...main.querySelectorAll("table")].map(t => ({
    classes: String(t.className || ""),
    headers: [...t.querySelectorAll("thead th")].map(th => short(txt(th), 30)),
    rows: t.querySelectorAll("tbody tr").length,
  }));

  const CARD_RE = /(card|offer|survey|task|game|item|row|list)/i;
  const freq = {};
  for (const el of main.querySelectorAll("[class]")) {
    if (!visible(el)) continue;
    for (const c of String(el.className).split(/\s+/)) {
      if (c && CARD_RE.test(c) && !/skeleton/i.test(c)) freq[c] = (freq[c] || 0) + 1;
    }
  }
  const classFreq = Object.entries(freq).sort((a, b) => b[1] - a[1]).slice(0, 30)
    .map(([cls, count]) => ({ cls, count }));

  // Container de card: classe repetida (>=3), sem aninhar a mesma classe; prefere "*-card"/"card"
  const notNested = cls => [...main.querySelectorAll("." + CSS.escape(cls))]
    .every(el => !el.querySelector("." + CSS.escape(cls)));
  const rank = cls => /(^|-)card$/i.test(cls) ? 0 : /card/i.test(cls) ? 1 : /offer/i.test(cls) ? 2 : 3;
  const cardClass = (classFreq
    .filter(({ cls, count }) => count >= 3 && /card|offer|item/i.test(cls) && notNested(cls))
    .sort((a, b) => rank(a.cls) - rank(b.cls) || b.count - a.count)[0] || {}).cls || null;
  let cards = cardClass ? [...main.querySelectorAll("." + CSS.escape(cardClass))].filter(visible) : [];
  // Página de card único (ex.: /clicks): amostra os .uk-card visíveis
  const singleCard = !cards.length;
  if (singleCard) cards = [...main.querySelectorAll(".uk-card")].filter(visible);
  const samples = cards.slice(0, sample).map(el => ({
    lines: txt(el).split("\n").map(s => short(s.trim(), 80)).filter(Boolean).slice(0, 8),
    buttons: [...el.querySelectorAll("button, a, [role='button']")].map(b => short(txt(b), 30)).filter(Boolean),
  }));

  const alerts = [...main.querySelectorAll(".uk-alert, [class*='empty'], [class*='no-data']")]
    .filter(visible).map(a => short(txt(a), 160)).filter(Boolean).slice(0, 10);

  return { title: document.title, headings, tabs, fields, tables, classFreq,
           cardClass: singleCard ? null : cardClass, cardCount: singleCard ? 0 : cards.length,
           singleCard, samples, alerts };
}
"""


def section_url(frame_url, path):
    """Mesma origem e query do iframe atual, trocando só o caminho (valores não são gravados)."""
    parts = urlsplit(frame_url)
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def map_section(page, frame, path, network):
    name = path.strip("/")

    start = len(network)
    print(f"\n[INFO] Seção {path}")
    for attempt in (1, 2):
        try:
            frame.goto(section_url(frame.url, path), wait_until="domcontentloaded")
            break
        except Exception as e:
            if attempt == 2 or "interrupted" not in str(e):
                raise
            print("[AVISO] navegação interrompida por redirect do próprio iframe; tentando de novo.")
            page.wait_for_timeout(3000)
    try:
        frame.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        print("[AVISO] networkidle não veio em 15s; seguindo.")
    page.wait_for_timeout(SETTLE_MS)
    try:
        frame.wait_for_function(READY_JS, timeout=READY_WAIT_MS)
    except Exception:
        print("[AVISO] ainda há placeholder de carregamento visível; salvando o que há.")

    # HTML fica fora do git (*_content.html): pode conter CSRF/JWT da sessão
    with open(os.path.join(SCREENSHOTS_DIR, f"timewall_{name}_content.html"), "w", encoding="utf-8") as f:
        f.write(frame.content())
    frame.frame_element().screenshot(path=os.path.join(SCREENSHOTS_DIR, f"timewall_{name}.png"))

    dom = frame.evaluate(SECTION_JS, {"sample": SAMPLE_CARDS})
    buttons = list_buttons(frame)
    requests = network[start:]

    result = {
        "section": path,
        "frame_url": sanitize_url(frame.url),
        **dom,
        "buttons": buttons,
        "network": requests,
        "network_summary": sorted({f"{n['method']} {n['host']}{n['path']}" for n in requests}),
        "defenses": classify_defenses(requests),
    }
    out = os.path.join(SCREENSHOTS_DIR, f"timewall_{name}_mapping.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"  títulos: {dom['headings'][:6]}")
    print(f"  abas/filtros: {dom['tabs'][:10]}")
    print(f"  card: {dom['cardClass'] or ('card único' if dom['singleCard'] else None)} x{dom['cardCount']} | tabelas: {len(dom['tables'])} "
          f"| campos: {len(dom['fields'])} | botões: {buttons['total']} | requisições: {len(requests)}")
    print(f"  defesas: {sorted(result['defenses'])}")
    print(f"  salvo em: {out}")


def run_sections(sections=SECTIONS):
    network, on_response = network_collector()
    with sync_playwright() as p:
        browser, context, page = open_context(p)
        page.on("response", on_response)
        session_ok = False
        try:
            print(f"[INFO] Abrindo: {TIMEWALL_URL}")
            page.goto(TIMEWALL_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(SETTLE_MS)
            if session_expired(page):
                print("[ERRO] Sessão expirada. Rode tests/test_timewall_with_session.py.")
                return
            session_ok = True
            frame = wait_timewall_frame(page)
            if frame is None:
                print(f"[ERRO] Nenhum frame de {TIMEWALL_DOMAIN} em {FRAME_WAIT_SECONDS}s.")
                return
            try:  # o iframe se redireciona para /featured logo após abrir
                frame.wait_for_url("**/featured**", timeout=20000)
                frame.wait_for_load_state("domcontentloaded")
            except Exception:
                print("[AVISO] iframe não chegou em /featured em 20s; seguindo.")
            for path in sections:
                try:
                    map_section(page, frame, path, network)
                except Exception as e:  # mensagem sem query string (tem uid/oid)
                    msg = re.sub(r"\?[^\s\"']*", "?…", str(e).splitlines()[0])
                    print(f"[ERRO] {path}: {type(e).__name__}: {msg}")
        finally:
            close_context(browser, context, trace_name="trace_sections", save_state=session_ok)


if __name__ == "__main__":
    # Opcional: só algumas seções, ex.: python tests/test_timewall_sections.py /surveys /clicks
    run_sections([a for a in sys.argv[1:] if a in SECTIONS] or SECTIONS)
