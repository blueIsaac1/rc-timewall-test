"""
Fase 4 — Prova de Conceito: Clicar em uma Oferta do Taskwall
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
)

STORAGE_STATE_PATH = "artifacts/storage_state.json"
TASKWALL_LIST_URL = "https://rollercoin.com/pt/taskwall/task-list"


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def run_click_offer():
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

        new_pages = []

        def on_page(new_page):
            new_pages.append(new_page)
            print(f"\n[INFO] Nova página/aba detectada: {new_page.url}")

        context.on("page", on_page)

        requests_made = []

        def on_request(request):
            requests_made.append({
                "url": request.url,
                "method": request.method,
            })

        page.on("request", on_request)

        print(f"[INFO] Navegando para: {TASKWALL_LIST_URL}")
        page.goto(TASKWALL_LIST_URL, wait_until="networkidle")
        page.wait_for_timeout(5000)

        title = page.title()
        url = page.url
        print(f"[INFO] Título: {title}")
        print(f"[INFO] URL: {url}")

        screenshot_path = os.path.join(SCREENSHOTS_DIR, "11_pof_before_click.png")
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"[INFO] Screenshot salvo: {screenshot_path}")

        print("\n[INFO] Procurando botões 'COMEÇAR'...")
        start_buttons = page.locator(":has-text('COMEÇAR')")
        start_count = start_buttons.count()
        print(f"  Encontrados: {start_count} botão(ões) 'COMEÇAR'")

        if start_count == 0:
            print("[INFO] Tentando 'CLAIM'...")
            start_buttons = page.locator(":has-text('CLAIM')")
            start_count = start_buttons.count()
            print(f"  Encontrados: {start_count} botão(ões) 'CLAIM'")

        if start_count > 0:
            btn = start_buttons.first
            btn_text = btn.inner_text(timeout=2000).strip()[:50]
            btn_classes = btn.evaluate("(el) => el.className || ''")
            print(f"\n[INFO] Clicando no primeiro botão: '{btn_text}'")
            print(f"  Classes: {btn_classes}")

            screenshot_before = os.path.join(SCREENSHOTS_DIR, "12_pof_before_click_btn.png")
            page.screenshot(path=screenshot_before, full_page=True)
            print(f"[INFO] Screenshot antes do clique: {screenshot_before}")

            btn.click(timeout=10000)
            print("[INFO] Clique executado!")

            page.wait_for_timeout(5000)

            screenshot_after = os.path.join(SCREENSHOTS_DIR, "13_pof_after_click.png")
            page.screenshot(path=screenshot_after, full_page=True)
            print(f"[INFO] Screenshot após clique: {screenshot_after}")

            new_url = page.url
            new_title = page.title()
            print(f"\n[INFO] Após clique:")
            print(f"  URL: {new_url}")
            print(f"  Título: {new_title}")
            print(f"  Mudou de URL: {new_url != url}")
            print(f"  Novas páginas/abas: {len(new_pages)}")

            frames = page.frames
            print(f"  Total de frames: {len(frames)}")
            for i, frame in enumerate(frames):
                print(f"    Frame {i}: URL={frame.url[:100]}...")

            print(f"\n[INFO] Requisições de rede totais: {len(requests_made)}")
            recent = [r for r in requests_made if 'taskwall' in r['url'] or 'offer' in r['url'] or 'click' in r['url'].lower()]
            print(f"  Requisições relacionadas a oferta: {len(recent)}")
            for r in recent[-5:]:
                print(f"    {r['method']} {r['url'][:150]}")
        else:
            print("\n[AVISO] Nenhum botão 'COMEÇAR' ou 'CLAIM' encontrado!")

        print("\n[INFO] Verificando elementos modais/popups...")
        modal_selectors = [
            ".widget-modal", ".modal", ".popup", ".dialog",
            "[class*='modal']", "[class*='popup']", "[class*='dialog']",
            ".offerwall-iframe", ".iframe-container",
        ]
        for sel in modal_selectors:
            try:
                count = page.locator(sel).count()
                if count > 0:
                    print(f"  {sel}: {count} elemento(s)")
            except Exception:
                pass

        html_path = os.path.join(SCREENSHOTS_DIR, "pof_final_snapshot.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(page.content())
        print(f"\n[INFO] HTML final salvo em: {html_path}")

        pof_path = os.path.join(SCREENSHOTS_DIR, "pof_results.json")
        pof_data = {
            "initial_url": url,
            "final_url": page.url,
            "initial_title": title,
            "final_title": page.title(),
            "start_button_count": start_count,
            "new_pages_count": len(new_pages),
            "new_pages_urls": [np.url for np in new_pages],
            "frame_count": len(page.frames),
            "total_requests": len(requests_made),
        }
        with open(pof_path, "w", encoding="utf-8") as f:
            json.dump(pof_data, f, indent=2, ensure_ascii=False)
        print(f"[INFO] Resultados da PoC salvos em: {pof_path}")

        trace_path = os.path.join(TRACES_DIR, "trace_pof.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        print("\n[INFO] Pressione ENTER para fechar o navegador...")
        input(">>> ")
        browser.close()
        print("\n[INFO] Prova de conceito concluída.")


if __name__ == "__main__":
    run_click_offer()