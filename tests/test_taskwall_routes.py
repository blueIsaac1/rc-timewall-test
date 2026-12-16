"""
Fase 3b — Explorar rotas internas do Taskwall e mapear seletores de ofertas
"""
import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
)

STORAGE_STATE_PATH = "artifacts/storage_state.json"
TASKWALL_BASE = "https://rollercoin.com/pt/taskwall"

ROUTES = [
    ("task-list", f"{TASKWALL_BASE}/task-list"),
    ("all-tasks", f"{TASKWALL_BASE}/all-tasks"),
    ("all-surveys", f"{TASKWALL_BASE}/all-surveys"),
]


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def run_routes():
    ensure_dirs()
    with sync_playwright() as p:
        print("[INFO] Iniciando navegador Chromium (modo visível)...")
        browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)

        context = browser.new_context(
            storage_state=STORAGE_STATE_PATH,
            record_video_dir=VIDEOS_DIR,
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True, sources=True)

        page = context.new_page()
        page.set_default_timeout(TIMEOUT)

        all_results = {}

        for route_name, route_url in ROUTES:
            print(f"\n{'='*60}")
            print(f"[INFO] Explorando rota: {route_name} -> {route_url}")
            print(f"{'='*60}")

            page.goto(route_url, wait_until="networkidle")
            page.wait_for_timeout(5000)

            title = page.title()
            url = page.url
            print(f"[INFO] Título: {title}")
            print(f"[INFO] URL: {url}")

            screenshot_path = os.path.join(SCREENSHOTS_DIR, f"10_{route_name}_loaded.png")
            page.screenshot(path=screenshot_path, full_page=True)
            print(f"[INFO] Screenshot salvo: {screenshot_path}")

            # Mapear botões
            print("\n[INFO] Botões encontrados:")
            buttons = page.locator("button, [role='button'], a.btn, .btn, input[type='button'], input[type='submit']")
            button_count = buttons.count()
            print(f"  Total: {button_count}")

            route_buttons = []
            for i in range(min(button_count, 50)):
                try:
                    btn = buttons.nth(i)
                    text = btn.inner_text(timeout=2000).strip()[:60] if btn.count() > 0 else ""
                    tag = btn.evaluate("(el) => el.tagName")
                    classes = btn.evaluate("(el) => el.className || ''")
                    visible = btn.is_visible(timeout=2000)
                    enabled = btn.is_enabled(timeout=2000)
                    print(f"  [{i}] {tag} | texto='{text}' | classes='{classes[:70]}' | visível={visible} | habilitado={enabled}")
                    route_buttons.append({
                        "index": i,
                        "tag": tag,
                        "text": text,
                        "classes": classes,
                        "visible": visible,
                        "enabled": enabled,
                    })
                except Exception as e:
                    print(f"  [{i}] erro: {e}")

            # Buscar ofertas (cards de oferta)
            print("\n[INFO] Buscando cards de oferta...")
            offer_selectors = [
                ".offer-card", ".offer-item", ".offerwall-card", ".task-card",
                "[class*='offer-card']", "[class*='offer-item']", "[class*='task-card']",
                ".offers-list-item", ".offerwall-offer", ".payout-offer",
            ]
            for sel in offer_selectors:
                try:
                    count = page.locator(sel).count()
                    if count > 0:
                        print(f"  {sel}: {count} elemento(s)")
                except Exception:
                    pass

            # Buscar por texto de recompensa (RLT)
            print("\n[INFO] Buscando elementos com 'RLT':")
            try:
                count = page.locator(":has-text('RLT')").count()
                print(f"  :has-text('RLT'): {count} elemento(s)")
            except Exception as e:
                print(f"  erro: {e}")

            # Buscar por botões de ação nas ofertas (como "COMEÇAR", "START", etc.)
            print("\n[INFO] Buscando botões de ação:")
            action_keywords = ["COMEÇAR", "START", "CLAIM", "RESGATAR", "COMPLETAR", "FAZER"]
            for kw in action_keywords:
                try:
                    count = page.locator(f":has-text('{kw}')").count()
                    if count > 0:
                        print(f"  '{kw}': {count} elemento(s)")
                except Exception:
                    pass

            # Salvar HTML
            html_path = os.path.join(SCREENSHOTS_DIR, f"taskwall_{route_name}.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(page.content())
            print(f"\n[INFO] HTML salvo em: {html_path}")

            all_results[route_name] = {
                "url": url,
                "title": title,
                "button_count": button_count,
                "buttons": route_buttons,
            }

        # Salvar resultados consolidados
        mapping_path = os.path.join(SCREENSHOTS_DIR, "mapping_results_routes.json")
        with open(mapping_path, "w", encoding="utf-8") as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        print(f"\n[INFO] Resultados consolidados salvos em: {mapping_path}")

        trace_path = os.path.join(TRACES_DIR, "trace_routes.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        print("\n[INFO] Pressione ENTER para fechar o navegador...")
        input(">>> ")
        browser.close()
        print("\n[INFO] Concluído.")


if __name__ == "__main__":
    run_routes()