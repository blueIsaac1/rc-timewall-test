"""
Fase 2 — Exploração com Login Manual

Fluxo:
1. Abre o navegador (visível)
2. Navega para o timewall (redireciona para login)
3. Pausa e aguarda o usuário fazer login manualmente
4. Após login, detecta se chegou ao timewall
5. Mapeia seletores reais da página
6. Tira screenshots e grava vídeo/trace
7. Imprime diagnóstico completo
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright
from config import (
    HEADLESS,
    SLOW_MO,
    TIMEOUT,
    SCREENSHOTS_DIR,
    VIDEOS_DIR,
    TRACES_DIR,
    TIMEWALL_URL,
    LOGIN_URL,
    LOGIN_WAIT_MESSAGE,
    SELECTORS,
)


def ensure_dirs():
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)


def is_on_timewall(page):
    """Verifica se a página atual é o timewall (não é login)."""
    url = page.url
    title = page.title()
    # Se ainda está no sign-in, não chegou ao timewall
    if "sign-in" in url.lower() or "login" in url.lower():
        return False
    # Se tem elementos do timewall na página
    for name, selector in SELECTORS.items():
        try:
            if page.locator(selector).count() > 0:
                return True
        except Exception:
            pass
    return True  # Se não é login e carregou, consideramos que chegou


def run_phase2():
    ensure_dirs()

    with sync_playwright() as p:
        print("[INFO] Iniciando navegador Chromium (modo visível)...")
        browser = p.chromium.launch(
            headless=HEADLESS,
            slow_mo=SLOW_MO,
        )

        context = browser.new_context(
            record_video_dir=VIDEOS_DIR,
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True, sources=True)

        page = context.new_page()
        page.set_default_timeout(TIMEOUT)

        # --- Passo 1: Navegar para o timewall (redireciona para login) ---
        print(f"[INFO] Navegando para: {TIMEWALL_URL}")
        page.goto(TIMEWALL_URL, wait_until="networkidle")

        print(f"[INFO] Título: {page.title()}")
        print(f"[INFO] URL: {page.url}")

        screenshot_path = os.path.join(SCREENSHOTS_DIR, "01_before_login.png")
        page.screenshot(path=screenshot_path, full_page=True)
        print(f"[INFO] Screenshot (antes do login): {screenshot_path}")

        # --- Passo 2: Pausa para login manual ---
        print(LOGIN_WAIT_MESSAGE)
        input(">>> Pressione ENTER após fazer login e chegar ao timewall...")

        # Aguarda estabilização após o login
        page.wait_for_timeout(3000)

        # --- Passo 3: Verificar se chegou ao timewall ---
        current_url = page.url
        current_title = page.title()
        print(f"\n[INFO] Após login:")
        print(f"  Título: {current_title}")
        print(f"  URL: {current_url}")

        if not is_on_timewall(page):
            print("\n[AVISO] Ainda parece estar na página de login.")
            print("Verifique se o login foi concluído corretamente.")
        else:
            print("\n[SUCESSO] Detectado que estamos no timewall!")

        # --- Passo 4: Diagnóstico dos seletores ---
        print("\n[INFO] Verificando seletores mapeados no timewall:")
        found_any = False
        for name, selector in SELECTORS.items():
            try:
                count = page.locator(selector).count()
                status = "✓" if count > 0 else "✗"
                if count > 0:
                    found_any = True
                print(f"  {status} {name}: {count} elemento(s)")
            except Exception as e:
                print(f"  ✗ {name}: erro ({e})")

        if not found_any:
            print("\n[AVISO] Nenhum seletor conhecido foi encontrado na página.")
            print("O DOM do timewall pode ser diferente do esperado.")

        # --- Passo 5: Capturar HTML para inspeção posterior ---
        html_path = os.path.join(SCREENSHOTS_DIR, "page_snapshot.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(page.content())
        print(f"\n[INFO] HTML salvo em: {html_path}")

        # --- Passo 6: Screenshot final ---
        screenshot_final = os.path.join(SCREENSHOTS_DIR, "02_after_login.png")
        page.screenshot(path=screenshot_final, full_page=True)
        print(f"[INFO] Screenshot (após login): {screenshot_final}")

        # --- Passo 7: Parar trace e salvar ---
        trace_path = os.path.join(TRACES_DIR, "trace_phase2.zip")
        context.tracing.stop(path=trace_path)
        print(f"[INFO] Trace salvo em: {trace_path}")

        # --- Passo 8: Manter navegador aberto para inspeção manual ---
        print("\n[INFO] Navegador mantido aberto para inspeção manual.")
        print("Pressione ENTER para fechar o navegador e encerrar.")
        input(">>> ")

        browser.close()
        print("\n[INFO] Fase 2 concluída.")


if __name__ == "__main__":
    run_phase2()