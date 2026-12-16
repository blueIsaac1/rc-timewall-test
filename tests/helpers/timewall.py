"""Funções comuns de leitura do iframe do timewall (sem clique, sem preenchimento)."""
import time
from urllib.parse import parse_qs, urlsplit

from config import TIMEWALL_DOMAIN

FRAME_WAIT_SECONDS = 30
MAX_BUTTONS = 60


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


def list_buttons(frame, max_items=MAX_BUTTONS):
    """Uma única leitura em JS (o slow_mo pesa em cada chamada do Playwright)."""
    result = frame.evaluate(BUTTONS_JS, max_items)
    for item in result["items"]:
        if item["href"]:
            item["href"] = sanitize_url(item["href"])
    return result


# Hosts de defesa de terceiros que também entram na coleta (além do timewall.io)
DEFENSE_HOSTS = ("verisoul", "challenges.cloudflare.com", "recaptcha", "hcaptcha")

# Camadas de defesa reconhecidas na rede: (camada, descrição, padrões em host+caminho).
# Classificação descritiva para o relatório; não é usada para contornar nada.
DEFENSE_LAYERS = [
    ("borda_cloudflare", "Desafio JS / bot management do Cloudflare",
     ("/cdn-cgi/challenge-platform", "challenges.cloudflare.com")),
    ("cloudflare_rum", "Telemetria de navegação (RUM) do Cloudflare", ("/cdn-cgi/rum",)),
    ("dispositivo_conta", "Verisoul: impressão digital do aparelho, multi-conta, VPN/proxy",
     ("verisoul",)),
    ("comportamento", "Coleta de comportamento/telemetria do v2.timewall.io",
     ("v2.timewall.io",)),
    ("captcha", "Captcha (reCAPTCHA / hCaptcha / Turnstile)",
     ("recaptcha", "hcaptcha", "turnstile")),
    ("sessao", "Checagem de sessão no servidor", ("/users/session-check",)),
]


def classify_defenses(network):
    """Agrupa as requisições registradas por camada de defesa: {camada: {descricao, requisicoes}}."""
    layers = {}
    for name, desc, patterns in DEFENSE_LAYERS:
        hits = sorted({f"{n['method']} {n['host']}{n['path']}" for n in network
                       if any(pat in f"{n['host']}{n['path']}" for pat in patterns)})
        if hits:
            layers[name] = {"descricao": desc, "requisicoes": hits}
    return layers


def network_collector():
    """Lista + handler de response: registra só método, status, tipo, host, caminho e nomes dos parâmetros."""
    network = []

    def on_response(response):
        url = response.url
        if TIMEWALL_DOMAIN not in url and not any(h in url for h in DEFENSE_HOSTS):
            return
        req = response.request
        entry = {"method": req.method, "status": response.status, "type": req.resource_type}
        entry.update(sanitize_url(response.url))
        network.append(entry)

    return network, on_response
