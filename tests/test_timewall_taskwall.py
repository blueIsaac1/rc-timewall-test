"""
Fase 3 — Acesso ao Timewall via Taskwall URL (com sessão salva)

URL descoberta: https://rollercoin.com/pt/taskwall
(obtida do HTML do jogo, não do iframe direto)
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
    SELECTORS,
)

TASKWALL_URL = "https://rollercoin.com/pt/taskwall"
STORAGE_STATE_PATH = "artifacts/storage_state.json"


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def run_taskwall():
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

        print(f"[INFO] Navegando para: {TASKWALL_URL}")
        page.goto(TASKWALL_URL, wait_until="networkidle")
        page.wait_for_timeout(5000)

        title = page.title()
        url = page.url
        print(f"[INFO] Título: {title}")
        print(f"[INFO] URL: {url}")
        is_login = "sign-in" in url.lower() or "login" in url.lower()
        print(f"[INFO] Está na página de login: {is_login}")

        screenshot_path = os.path.join(SCREENSHOTS_DIR, "08_taskwall_loaded.png")
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"[INFO] Screenshot salvo: {screenshot_path}")

        print("\n[INFO] ========== MAPEAMENTO DE SELETORES (TASKWALL) ==========\n")
        results = {}
        for name, selector in SELECTORS.items():
            try:
                locator = page.locator(selector)
                count = locator.count()
                results[name] = {"selector": selector, "count": count, "found": count > 0}
                status = "✓" if count > 0 else "✗"
                print(f"  {status} {name}: {count} elemento(s) | {selector}")
            except Exception as e:
                results[name] = {"selector": selector, "count": 0, "found": False, "error": str(e)}
                print(f"  ✗ {name}: erro ({e})")

        print("\n[INFO] ========== BOTÕES ENCONTRADOS ==========\n")
        buttons = page.locator("button, [role='button'], a.btn, .btn, input[type='button'], input[type='submit']")
        button_count = buttons.count()
        print(f"Total de botões/clicáveis: {button_count}")

        for i in range(min(button_count, 40)):
            try:
                btn = buttons.nth(i)
                text = btn.inner_text(timeout=2000).strip()[:50] if btn.count() > 0 else ""
                tag = btn.evaluate("(el) => el.tagName")
                classes = btn.evaluate("(el) => el.className || ''")
                visible = btn.is_visible(timeout=2000)
                enabled = btn.is_enabled(timeout=2000)
                print(f"  [{i}] {tag} | texto='{text}' | classes='{classes[:60]}' | visível={visible} | habilitado={enabled}")
            except Exception as e:
                print(f"  [{i}] erro ao inspecionar: {e}")

        print("\n[INFO] ========== BUSCA POR PALAVRAS-CHAVE ==========\n")
        keywords = ["VIEW", "Ver", "Click", "Clique", "timewall", "taskwall", "recompensa", "RLT", "seg", "sec", "Offer", "offer"]
        for kw in keywords:
            try:
                count = page.locator(f":has-text('{kw}')").count()
                print(f"  '{kw}': {count} elemento(s)")
            except Exception as e:
                print(f"  '{kw}': erro ({e})")

        html_path = os.path.join(SCREENSHOTS_DIR, "taskwall_snapshot.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(page.content())
        print(f"\n[INFO] HTML salvo em: {html_path}")

        mapping_path = os.path.join(SCREENSHOTS_DIR, "mapping_results_taskwall.json")
        mapping_data = {
            "url": page.url,
            "title": page.title(),
            "is_login_page": is_login,
            "selectors": results,
            "button_count": button_count,
        }
        with open(mapping_path, "w", encoding="utf-8") as f:
            json.dump(mapping_data, f, indent=2, ensure_ascii=False)
        print(f"[INFO] Resultados salvos em: {mapping_path}")

        screenshot_final = os.path.join(SCREENSHOTS_DIR, "09_taskwall_mapped.png")
        page.screenshot(path=screenshot_final, full_page=True)
        print(f"[INFO] Screenshot final salvo: {screenshot_final}")

        trace_path = os.path.join(TRACES_DIR, "trace_taskwall.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        print("\n[INFO] Pressione ENTER para fechar o navegador...")
        input(">>> ")
        browser.close()
        print("\n[INFO] Concluído.")


if __name__ == "__main__":
    run_taskwall()