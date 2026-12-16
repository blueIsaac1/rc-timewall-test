"""
Fase 2b — Mapeamento de Seletores do Timewall
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
    TIMEWALL_URL, SELECTORS,
)


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def run_mapping():
    ensure_dirs()
    with sync_playwright() as p:
        print("[INFO] Iniciando navegador Chromium (modo visível)...")
        browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)
        context = browser.new_context(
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

        screenshot_path = os.path.join(SCREENSHOTS_DIR, "03_timewall_loaded.png")
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"[INFO] Screenshot salvo: {screenshot_path}")

        # --- Mapeamento de seletores ---
        print("\n[INFO] ========== MAPEAMENTO DE SELETORES ==========\n")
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

        # --- Botões na página ---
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

        # --- Busca por palavras-chave ---
        print("\n[INFO] ========== BUSCA POR PALAVRAS-CHAVE ==========\n")
        keywords = ["VIEW", "Ver", "Click", "Clique", "timewall", "lado", "recompensa", "RLT"]
        for kw in keywords:
            try:
                count = page.locator(f":has-text('{kw}')").count()
                print(f"  '{kw}': {count} elemento(s)")
            except Exception as e:
                print(f"  '{kw}': erro ({e})")

        # --- Salvar HTML ---
        html_path = os.path.join(SCREENSHOTS_DIR, "timewall_snapshot.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(page.content())
        print(f"\n[INFO] HTML salvo em: {html_path}")

        # --- Salvar resultados em JSON ---
        mapping_path = os.path.join(SCREENSHOTS_DIR, "mapping_results.json")
        mapping_data = {
            "url": url,
            "title": title,
            "is_login_page": is_login,
            "selectors": results,
            "button_count": button_count,
        }
        with open(mapping_path, "w", encoding="utf-8") as f:
            json.dump(mapping_data, f, indent=2, ensure_ascii=False)
        print(f"[INFO] Resultados salvos em: {mapping_path}")

        # --- Screenshot final ---
        screenshot_final = os.path.join(SCREENSHOTS_DIR, "04_timewall_mapped.png")
        page.screenshot(path=screenshot_final, full_page=True)
        print(f"[INFO] Screenshot final salvo: {screenshot_final}")

        # --- Parar trace ---
        trace_path = os.path.join(TRACES_DIR, "trace_mapping.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        print("\n[INFO] ========== PRÓXIMOS PASSOS ==========\n")
        print("1. Verifique os screenshots e o HTML em artifacts/screenshots/")
        print("2. Se ainda está na página de login, faça login manualmente")
        print("3. Se chegou ao timewall, os seletores foram mapeados acima")
        print("4. Pressione ENTER para fechar o navegador")
        input(">>> ")

        browser.close()
        print("\n[INFO] Mapeamento concluído.")


if __name__ == "__main__":
    run_mapping()