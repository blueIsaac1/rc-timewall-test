# Configurações do projeto rollercoin-timewall-eval

# Navegador
HEADLESS = False           # False = navegador visível para login manual
SLOW_MO = 500              # Atraso entre ações (ms)
TIMEOUT = 30000            # Timeout padrão (ms)

# URL alvo
TIMEWALL_URL = "https://rollercoin.com/pt/iframe?code=timewall&content_type=offers"
LOGIN_URL = "https://rollercoin.com/pt/sign-in"

# Diretórios de artefatos
ARTIFACTS_DIR = "artifacts"
SCREENSHOTS_DIR = "artifacts/screenshots"
VIDEOS_DIR = "artifacts/videos"
TRACES_DIR = "artifacts/traces"

# Seletores do timewall (serão ajustados após inspeção real)
SELECTORS = {
    "campaign_card": ".campaign-card, .offer-card, [data-testid='campaign-card']",
    "view_button": "button:has-text('VIEW'), button:has-text('Ver'), [data-testid='view-button']",
    "duration_text": "text=5 sec, text=seg, .duration, [data-testid='duration']",
    "reward_text": "text=RLT, .reward, [data-testid='reward']",
    "campaign_id": "text=Campaign ID:, [data-testid='campaign-id']",
    "timewall_logo": "img[alt*='timewall'], img[alt*='Timewall'], .timewall-logo",
    "disclaimer": ".disclaimer, .disclaimer-text",
}

# Mensagem exibida ao usuário durante a pausa para login
LOGIN_WAIT_MESSAGE = """
╔═══════════════════════════════════════════════════════════════════╗
║  AGUARDANDO LOGIN MANUAL                                          ║
║                                                                   ║
║  O navegador está aberto na página de login do RollerCoin.        ║
║  Por favor:                                                       ║
║    1. Faça login com suas credenciais                             ║
║    2. Aguarde ser redirecionado para o timewall                   ║
║    3. Volte aqui e pressione ENTER para continuar                 ║
║                                                                   ║
║  Pressione ENTER após concluir o login...                         ║
╚═══════════════════════════════════════════════════════════════════╝
"""