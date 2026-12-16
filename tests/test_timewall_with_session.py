"""
Fase 2c — Timewall com Sessão Salva (storage_state)
"""
import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    STORAGE_STATE_PATH,
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
    TIMEWALL_URL, SELECTORS,
)



LOGIN_WAIT_SECONDS = 300


def wait_for_login(page):
    """Espera a URL sair do /sign-in (login concluído no navegador), sem precisar de ENTER."""
    deadline = time.time() + LOGIN_WAIT_SECONDS
    while time.time() < deadline:
        url = page.url.lower()
        if "sign-in" not in url and "login" not in url:
            return True
        page.wait_for_timeout(2000)
    print("[AVISO] Tempo de login esgotado.")
    return False


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def run_with_session():
    ensure_dirs()
    with sync_playwright() as p:
        print("[INFO] Iniciando navegador Chromium (modo visível)...")
        browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)

        storage_state = None
        if os.path.exists(STORAGE_STATE_PATH):
            print(f"[INFO] Usando storage_state existente: {STORAGE_STATE_PATH}")
            storage_state = STORAGE_STATE_PATH

        context = browser.new_context(
            storage_state=storage_state,
            record_video_dir=VIDEOS_DIR,
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True, sources=True)

        page = context.new_page()
        page.set_default_timeout(TIMEOUT)

        print(f"[INFO] Navegando para: {TIMEWALL_URL}")
        page.goto(TIMEWALL_URL, wait_until="networkidle")
        page.wait_for_timeout(3000)

        title = page.title()
        url = page.url
        print(f"[INFO] Título: {title}")
        print(f"[INFO] URL: {url}")
        is_login = "sign-in" in url.lower() or "login" in url.lower()
        print(f"[INFO] Está na página de login: {is_login}")

        screenshot_path = os.path.join(SCREENSHOTS_DIR, "05_before_login_session.png")
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"[INFO] Screenshot salvo: {screenshot_path}")

        if is_login:
            print("\n" + "="*60)
            print("AGUARDANDO LOGIN MANUAL")
            print("="*60)
            print(f"Faça login no navegador (o código chega por e-mail). Aguardo até {LOGIN_WAIT_SECONDS // 60} min.")
            if sys.stdin.isatty():
                print("(ou pressione ENTER aqui quando terminar)")
            wait_for_login(page)

            page.wait_for_timeout(3000)
            url = page.url
            title = page.title()
            is_login = "sign-in" in url.lower() or "login" in url.lower()
            print(f"[INFO] Após login - URL: {url}")
            print(f"[INFO] Após login - Título: {title}")
            print(f"[INFO] Ainda na página de login: {is_login}")

            context.storage_state(path=STORAGE_STATE_PATH)
            print(f"[INFO] Sessão salva em: {STORAGE_STATE_PATH}")

        if not is_login:
            print("\n[INFO] ✓ Acesso ao timewall liberado!")
            page.wait_for_timeout(3000)

            screenshot_tw = os.path.join(SCREENSHOTS_DIR, "06_timewall_access.png")
            page.screenshot(path=screenshot_tw, full_page=True)
            print(f"[INFO] Screenshot do timewall: {screenshot_tw}")

            print("\n[INFO] ========== MAPEAMENTO DE SELETORES (TIMEWALL) ==========\n")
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

            for i in range(min(button_count, 30)):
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
            keywords = ["VIEW", "Ver", "Click", "Clique", "timewall", "lado", "recompensa", "RLT", "seg", "sec"]
            for kw in keywords:
                try:
                    count = page.locator(f":has-text('{kw}')").count()
                    print(f"  '{kw}': {count} elemento(s)")
                except Exception as e:
                    print(f"  '{kw}': erro ({e})")

            html_path = os.path.join(SCREENSHOTS_DIR, "timewall_logged_snapshot.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(page.content())
            print(f"\n[INFO] HTML salvo em: {html_path}")

            mapping_path = os.path.join(SCREENSHOTS_DIR, "mapping_results_logged.json")
            mapping_data = {
                "url": page.url,
                "title": page.title(),
                "is_login_page": False,
                "selectors": results,
                "button_count": button_count,
            }
            with open(mapping_path, "w", encoding="utf-8") as f:
                json.dump(mapping_data, f, indent=2, ensure_ascii=False)
            print(f"[INFO] Resultados salvos em: {mapping_path}")

            screenshot_final = os.path.join(SCREENSHOTS_DIR, "07_timewall_mapped_logged.png")
            page.screenshot(path=screenshot_final, full_page=True)
            print(f"[INFO] Screenshot final salvo: {screenshot_final}")
        else:
            print("\n[INFO] ✗ Ainda na página de login após tentativa.")

        trace_path = os.path.join(TRACES_DIR, "trace_session.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        if sys.stdin.isatty():
            print("\n[INFO] Pressione ENTER para fechar o navegador...")
            try:
                input(">>> ")
            except EOFError:
                pass
        browser.close()
        print("\n[INFO] Concluído.")


if __name__ == "__main__":
    run_with_session()