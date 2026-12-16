"""
Fase 5 — Exploração do Iframe do Timewall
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
IFRAME_URL = "https://rollercoin.com/pt/iframe?code=timewall&content_type=offers"

def run_iframe_exploration():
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

        print(f"[INFO] Navegando para: {IFRAME_URL}")
        page.goto(IFRAME_URL, wait_until="networkidle")
        page.wait_for_timeout(5000)

        title = page.title()
        url = page.url
        print(f"[INFO] Título da página principal: {title}")
        print(f"[INFO] URL da página principal: {url}")


        print("\n[INFO] Detectando iframes na página...")
        frames = page.frames
        print(f"  Total de frames: {len(frames)}")
        for i, frame in enumerate(frames):
            print(f"  Frame {i}: URL={frame.url[:150]}...")

        iframe_elements = page.locator("iframe")
        iframe_count = iframe_elements.count()
        print(f"\n[INFO] Elementos <iframe> encontrados: {iframe_count}")
        for i in range(iframe_count):
            try:
                iframe_el = iframe_elements.nth(i)
                src = iframe_el.get_attribute("src") or "sem src"
                name = iframe_el.get_attribute("name") or "sem nome"
                print(f"  [iframe {i}] src={src[:150]} | name={name}")
            except Exception as e:
                print(f"  [iframe {i}] erro: {e}")
        screenshot_main = os.path.join(SCREENSHOTS_DIR, "14_iframe_main_page.png")
        page.screenshot(path=screenshot_main, full_page=True)
        print(f"[INFO] Screenshot da página principal: {screenshot_main}")


def ensure_dirs():

        iframe_found = False
        for i, frame in enumerate(frames):
            if frame.url and "about:blank" not in frame.url and "rollercoin" in frame.url:
                print(f"\n[INFO] Tentando acessar contexto do frame {i}: {frame.url[:100]}...")
                try:
                    iframe_el = iframe_elements.nth(i)
                    frame.wait_for_load_state("networkidle", timeout=10000)

                    iframe_html = frame.content()
                    print(f"[INFO] HTML do iframe capturado: {len(iframe_html)} caracteres")

                    iframe_html_path = os.path.join(SCREENSHOTS_DIR, "iframe_content.html")
                    with open(iframe_html_path, "w", encoding="utf-8") as f:
                        f.write(iframe_html)
                    print(f"[INFO] HTML do iframe salvo em: {iframe_html_path}")

                    iframe_screenshot = os.path.join(SCREENSHOTS_DIR, "15_iframe_content.png")
                    frame.screenshot(path=iframe_screenshot, full_page=True)

                    print("\n[INFO] Mapeando seletores dentro do iframe...")
                    selectors_iframe = {
                        "campaign_card": ".campaign-card, .offer-card, [data-testid='campaign-card']",
                        "view_button": "button:has-text('VIEW'), button:has-text('Ver'), [data-testid='view-button']",
                        "duration_text": "text=5 sec, text=seg, .duration, [data-testid='duration']",
                        "reward_text": "text=RLT, .reward, [data-testid='reward']",
                        "campaign_id": "text=Campaign ID:, [data-testid='campaign-id']",
                        "timewall_logo": "img[alt*='timewall'], img[alt*='Timewall'], .timewall-logo",
                        "disclaimer": ".disclaimer, .disclaimer-text",
                        "payout_button": "button, [role='button'], .payout-button",
                    }

                    iframe_results = {}
                    for name, selector in selectors_iframe.items():
                        try:
                            locator = frame.locator(selector)
                            count = locator.count()
                            iframe_results[name] = {"selector": selector, "count": count, "found": count > 0}
                            status = "✓" if count > 0 else "✗"
                            print(f"  {status} {name}: {count} elemento(s) | {selector}")
                        except Exception as e:
                            iframe_results[name] = {"selector": selector, "count": 0, "found": False, "error": str(e)}
                            print(f"  ✗ {name}: erro ({e})")

                    print("\n[INFO] Botões dentro do iframe:")
                    iframe_buttons = frame.locator("button, [role='button'], a.btn, .btn, input[type='button'], input[type='submit']")
                    iframe_button_count = iframe_buttons.count()
                    print(f"  Total: {iframe_button_count}")
                    for j in range(min(iframe_button_count, 30)):
                        try:
                            btn = iframe_buttons.nth(j)
                            text = btn.inner_text(timeout=2000).strip()[:50] if btn.count() > 0 else ""
                            tag = btn.evaluate("(el) => el.tagName")
                            classes = btn.evaluate("(el) => el.className || ''")
                            visible = btn.is_visible(timeout=2000)
                            enabled = btn.is_enabled(timeout=2000)
                            print(f"  [{j}] {tag} | texto='{text}' | classes='{classes[:60]}' | visível={visible} | habilitado={enabled}")
                        except Exception as e:
                            print(f"  [{j}] erro: {e}")
                    print(f"[INFO] Screenshot do iframe: {iframe_screenshot}")
    for d in [SCREENSHOTS_DIR, VIDEOS_DIR, TRACES_DIR]:
        os.makedirs(d, exist_ok=True)