"""Abertura do navegador com a sessão salva, comum aos scripts de exploração."""
import os

from config import (
    HEADLESS, SLOW_MO, TIMEOUT,
    SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR,
    STORAGE_STATE_PATH,
)


def ensure_dirs():
    for d in (SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR):
        os.makedirs(d, exist_ok=True)


def open_context(p, record=True):
    """Abre o Chromium com a sessão salva. Retorna (browser, context, page)."""
    if not os.path.exists(STORAGE_STATE_PATH):
        raise SystemExit(
            f"[ERRO] Sessão não encontrada em {STORAGE_STATE_PATH}.\n"
            "Rode tests/test_timewall_with_session.py para fazer login e salvar a sessão."
        )
    ensure_dirs()
    browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)
    options = {"storage_state": STORAGE_STATE_PATH}
    if record:
        options["record_video_dir"] = VIDEOS_DIR
        options["record_video_size"] = {"width": 1280, "height": 720}
    context = browser.new_context(**options)
    if record:
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
    page = context.new_page()
    page.set_default_timeout(TIMEOUT)
    return browser, context, page


def close_context(browser, context, trace_name=None, save_state=False):
    """Salva o trace (se houver nome), regrava a sessão (se válida) e fecha tudo.

    save_state=True guarda o token renovado pelo site durante a rodada, para a
    sessão não expirar entre execuções. Só passe True se a sessão foi validada.
    """
    if save_state:
        context.storage_state(path=STORAGE_STATE_PATH)
        print(f"[INFO] Sessão atualizada em: {STORAGE_STATE_PATH}")
    if trace_name:
        path = os.path.join(TRACES_DIR, f"{trace_name}.zip")
        context.tracing.stop(path=path)
        print(f"[INFO] Trace salvo em: {path}")
    context.close()
    browser.close()


def session_expired(page):
    return "sign-in" in page.url
