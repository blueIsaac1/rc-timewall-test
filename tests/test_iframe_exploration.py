"""
Fase 5 — Mapeamento do iframe do Timewall (somente leitura)

Abre o timewall com a sessão salva, localiza o frame do timewall.io e registra:
- HTML e screenshot da página e do iframe;
- inventário das ofertas (título, duração, recompensa, Campaign ID, classes do card);
- inventário de botões e links (texto, classes, visível, habilitado);
- quais seletores de config.SELECTORS batem;
- requisições de rede do timewall.io (método, host, caminho, nomes dos parâmetros, status, tipo).

Este script NÃO clica, NÃO preenche e NÃO inicia ofertas: as ofertas são
visualizações pagas por anunciantes, e clique automatizado seria tráfego falso.
A rede é registrada sem corpo, sem headers e sem valores de query string.
"""
import json
import os
import sys
import time
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import SCREENSHOTS_DIR, SELECTORS, TIMEWALL_DOMAIN, TIMEWALL_URL
from tests.helpers.session import close_context, open_context, session_expired

FRAME_WAIT_SECONDS = 30
SETTLE_MS = 5000
MAX_BUTTONS = 60
OUTPUT_JSON = os.path.join(SCREENSHOTS_DIR, "iframe_mapping.json")

# Coleta no DOM do iframe, só leitura: acha o menor container de cada
# "Campaign ID" (ou de classes de card) e extrai texto e atributos.
OFFERS_JS = r"""
() => {
  const textOf = el => (el.innerText || "").trim();
  const seen = new Set();
  const cards = [];

  const addCard = el => {
    if (!el || seen.has(el)) return;
    seen.add(el);
    const text = textOf(el);
    if (!text) return;
    const lines = text.split("\n").map(s => s.trim()).filter(Boolean);
    const pick = re => { const m = text.match(re); return m ? m[1].trim() : null; };
    const buttons = [...el.querySelectorAll("button, a, [role='button']")]
      .map(b => textOf(b)).filter(Boolean);
    cards.push({
      tag: el.tagName.toLowerCase(),
      classes: el.className && el.className.baseVal === undefined ? el.className : "",
      title: lines[0] || null,
      duration: pick(/(\d+\s*(?:sec|seg|s|min)\b)/i),
      reward: pick(/([\d.,]+\s*(?:RLT|RST|pts?|points?|coins?))/i),
      campaign_id: pick(/Campaign ID:?\s*([\w-]+)/i),
      buttons,
      lines: lines.slice(0, 8),
    });
  };

  // 1) Containers de "Campaign ID": sobe até o ancestral que tem botão/link
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    if (!/Campaign ID/i.test(walker.currentNode.nodeValue)) continue;
    let el = walker.currentNode.parentElement;
    while (el && el !== document.body && !el.querySelector("button, a, [role='button']")) {
      el = el.parentElement;
    }
    addCard(el);
  }

  // 2) Fallback por classe, quando não há "Campaign ID" no texto
  if (cards.length === 0) {
    const candidates = [...document.querySelectorAll("[class]")].filter(el =>
      /(campaign|offer|task|card)/i.test(String(el.className)));
    // fica só com os menores (sem outro candidato dentro)
    candidates
      .filter(el => !candidates.some(o => o !== el && el.contains(o)))
      .slice(0, 80)
      .forEach(addCard);
  }

  const tabs = [...document.querySelectorAll("[role='tab'], nav a, nav button, [class*='tab']")]
    .map(t => ({ text: textOf(t), classes: String(t.className || ""),
                 selected: t.getAttribute("aria-selected") }))
    .filter(t => t.text && t.text.length < 60);

  return { title: document.title, url: location.href, cards, tabs };
}
"""


def sanitize_url(url):
    """Host + caminho + nomes dos parâmetros (sem valores: podem ter id de usuário/hash)."""
    parts = urlsplit(url)
    return {
        "host": parts.netloc,
        "path": parts.path,
        "query_params": sorted(parse_qs(parts.query, keep_blank_values=True).keys()),
    }


def wait_timewall_frame(page):
    deadline = time.time() + FRAME_WAIT_SECONDS
    while time.time() < deadline:
        for frame in page.frames:
            if TIMEWALL_DOMAIN in (frame.url or ""):
                return frame
        page.wait_for_timeout(1000)
    return None


def check_selectors(frame):
    results = {}
    for name, selector in SELECTORS.items():
        try:
            count = frame.locator(selector).count()
            results[name] = {"selector": selector, "count": count, "found": count > 0}
        except Exception as e:  # seletor inválido para o Playwright
            results[name] = {"selector": selector, "count": 0, "found": False, "error": str(e)[:200]}
        mark = "✓" if results[name]["found"] else "✗"
        print(f"  {mark} {name}: {results[name]['count']} | {selector}")
    return results


def list_buttons(frame):
    items = []
    locator = frame.locator("button, [role='button'], a")
    total = locator.count()
    for i in range(min(total, MAX_BUTTONS)):
        el = locator.nth(i)
        try:
            info = el.evaluate(
                "el => ({tag: el.tagName.toLowerCase(), text: (el.innerText || '').trim().slice(0, 60),"
                " classes: String(el.className || '').slice(0, 120),"
                " href: el.tagName === 'A' ? el.getAttribute('href') : null})"
            )
            info["visible"] = el.is_visible()
            info["enabled"] = el.is_enabled()
            if info.get("href"):
                info["href"] = sanitize_url(info["href"])
            items.append(info)
        except Exception as e:
            items.append({"index": i, "error": str(e)[:200]})
    return {"total": total, "items": items}


def run_iframe_exploration():
    network = []

    def on_response(response):
        if TIMEWALL_DOMAIN not in response.url:
            return
        req = response.request
        entry = {"method": req.method, "status": response.status, "type": req.resource_type}
        entry.update(sanitize_url(response.url))
        network.append(entry)

    with sync_playwright() as p:
        browser, context, page = open_context(p)
        page.on("response", on_response)
        try:
            print(f"[INFO] Abrindo: {TIMEWALL_URL}")
            page.goto(TIMEWALL_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(SETTLE_MS)

            if session_expired(page):
                print("[ERRO] Sessão expirada (redirecionou para /sign-in).")
                print("       Rode tests/test_timewall_with_session.py para renovar o login.")
                return

            page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "14_iframe_main_page.png"), full_page=True)

            frames = [{"name": f.name, **sanitize_url(f.url)} for f in page.frames if f.url]
            print(f"[INFO] Frames na página: {len(frames)}")

            frame = wait_timewall_frame(page)
            if frame is None:
                print(f"[ERRO] Nenhum frame de {TIMEWALL_DOMAIN} em {FRAME_WAIT_SECONDS}s.")
                result = {"page_url": sanitize_url(page.url), "frames": frames, "timewall_frame": None}
            else:
                print(f"[INFO] Frame do timewall: {sanitize_url(frame.url)}")
                try:
                    frame.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    print("[AVISO] networkidle não veio em 15s; seguindo com o que carregou.")
                page.wait_for_timeout(2000)

                with open(os.path.join(SCREENSHOTS_DIR, "iframe_content.html"), "w", encoding="utf-8") as f:
                    f.write(frame.content())
                frame.frame_element().screenshot(path=os.path.join(SCREENSHOTS_DIR, "15_iframe_content.png"))

                dom = frame.evaluate(OFFERS_JS)
                print(f"[INFO] Ofertas encontradas: {len(dom['cards'])} | abas: {len(dom['tabs'])}")
                for c in dom["cards"][:15]:
                    print(f"  - {c['title']!r} | duração={c['duration']} | recompensa={c['reward']} "
                          f"| campaign_id={c['campaign_id']} | botões={c['buttons']}")

                print("[INFO] Seletores do config.SELECTORS no iframe:")
                selectors = check_selectors(frame)
                buttons = list_buttons(frame)
                print(f"[INFO] Botões/links no iframe: {buttons['total']}")

                result = {
                    "page_url": sanitize_url(page.url),
                    "frames": frames,
                    "timewall_frame": sanitize_url(frame.url),
                    "frame_title": dom["title"],
                    "tabs": dom["tabs"],
                    "offers": dom["cards"],
                    "selectors": selectors,
                    "buttons": buttons,
                }

            result["network"] = network
            result["network_summary"] = sorted({f"{n['method']} {n['host']}{n['path']}" for n in network})
            with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"[INFO] Requisições do {TIMEWALL_DOMAIN}: {len(network)}")
            print(f"[INFO] Mapeamento salvo em: {OUTPUT_JSON}")
        finally:
            close_context(browser, context, trace_name="trace_iframe")


if __name__ == "__main__":
    run_iframe_exploration()
