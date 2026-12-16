"""
Fase 5 — Mapeamento do iframe do Timewall (somente leitura)

Abre o timewall com a sessão salva, localiza o frame do timewall.io e registra:
- HTML e screenshot da página e do iframe;
- inventário por tipo: click (Campaign ID, recompensa, duração), surveys, games, tasks, carrosséis e menu;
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
CONTENT_WAIT_MS = 20000
CONTENT_READY_JS = """() => {
  const t = document.querySelector('.click-campaign-card .click-title');
  const clickReady = !t || !/Loading/i.test(t.innerText);
  const skeletons = [...document.querySelectorAll('.featured-task-card-skeleton')]
    .filter(el => el.offsetWidth || el.offsetHeight).length;
  return clickReady && skeletons === 0;
}"""

# Coleta no DOM do iframe, só leitura, por tipo de oferta da página featured.
# Recebe config.SELECTORS; não clica, só lê texto e atributos.
OFFERS_JS = r"""
(S) => {
  const txt = el => (el && el.innerText || "").trim() || null;
  const one = (root, sel) => txt(root.querySelector(sel));
  const visible = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);

  const cards = (cardSel, fields) => [...document.querySelectorAll(cardSel)]
    .filter(el => !/skeleton/.test(el.className))
    .map(el => {
      const o = { visible: visible(el) };
      for (const [k, sel] of Object.entries(fields)) o[k] = one(el, sel);
      return o;
    });

  const click = document.querySelector(S.click_card);
  const view = click && click.querySelector("a.click-view-btn");
  const clickInfo = click ? {
    title: one(document, S.click_title),
    campaign_id: one(document, S.click_campaign_id),
    reward: one(document, S.click_reward),
    duration_sec: one(document, S.click_duration),
    view_button_present: !!view,
    view_button_target: view ? view.getAttribute("target") : null,
    unavailable_visible: !!document.querySelector(S.clicks_unavailable)
      && visible(document.querySelector(S.clicks_unavailable)),
  } : null;

  const carousels = [...document.querySelectorAll(S.carousel_section)].map(c => ({
    title: one(c, ".carousel-title"),
    items: c.querySelectorAll(".swiper-slide").length,
  }));

  // Menu lateral: seções do timewall (só caminho, sem query)
  const menu = [...document.querySelectorAll("a[href]")]
    .map(a => ({ text: txt(a), href: a.getAttribute("href") }))
    .filter(m => m.text && m.text.length < 40 && /^\/[a-z]/i.test(m.href || ""))
    .map(m => ({ text: m.text, path: m.href.split("?")[0] }))
    .filter((m, i, arr) => arr.findIndex(x => x.path === m.path && x.text === m.text) === i);

  return {
    title: document.title,
    click: clickInfo,
    carousels,
    surveys: cards(S.survey_card, { points: ".featured-survey-card-points-value",
                                    time: ".featured-survey-card-time" }),
    games: cards(S.game_card, { title: ".featured-game-card-title",
                                points: ".featured-game-card-points",
                                platform: ".featured-game-card-platform" }),
    tasks: cards(S.task_card, { title: ".featured-task-card-title",
                                points: ".featured-task-card-points" }),
    menu,
  };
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


BUTTONS_JS = """(max) => {
  const els = [...document.querySelectorAll("button, [role='button'], a")];
  return { total: els.length, items: els.slice(0, max).map(el => ({
    tag: el.tagName.toLowerCase(),
    text: (el.innerText || "").trim().slice(0, 60),
    classes: String(el.className || "").slice(0, 120),
    href: el.tagName === "A" ? el.getAttribute("href") : null,
    visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length),
    enabled: !el.disabled && el.getAttribute("aria-disabled") !== "true",
  })) };
}"""


def list_buttons(frame):
    """Uma única leitura em JS (o slow_mo pesa em cada chamada do Playwright)."""
    result = frame.evaluate(BUTTONS_JS, MAX_BUTTONS)
    for item in result["items"]:
        if item["href"]:
            item["href"] = sanitize_url(item["href"])
    return result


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
                try:  # espera o click e os carrosséis saírem do placeholder antes de salvar
                    frame.wait_for_function(CONTENT_READY_JS, timeout=CONTENT_WAIT_MS)
                except Exception:
                    print("[AVISO] Conteúdo ainda carregando (click/tasks); salvando o que há.")

                with open(os.path.join(SCREENSHOTS_DIR, "iframe_content.html"), "w", encoding="utf-8") as f:
                    f.write(frame.content())
                frame.frame_element().screenshot(path=os.path.join(SCREENSHOTS_DIR, "15_iframe_content.png"))

                dom = frame.evaluate(OFFERS_JS, SELECTORS)
                print(f"[INFO] Click: {dom['click']}")
                print(f"[INFO] Carrosséis: {dom['carousels']}")
                print(f"[INFO] Surveys: {len(dom['surveys'])} | games: {len(dom['games'])} "
                      f"| tasks: {len(dom['tasks'])} | itens de menu: {len(dom['menu'])}")

                print("[INFO] Seletores do config.SELECTORS no iframe:")
                selectors = check_selectors(frame)
                buttons = list_buttons(frame)
                print(f"[INFO] Botões/links no iframe: {buttons['total']}")

                result = {
                    "page_url": sanitize_url(page.url),
                    "frames": frames,
                    "timewall_frame": sanitize_url(frame.url),
                    "frame_title": dom["title"],
                    "click": dom["click"],
                    "carousels": dom["carousels"],
                    "surveys": dom["surveys"],
                    "games": dom["games"],
                    "tasks": dom["tasks"],
                    "menu": dom["menu"],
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
