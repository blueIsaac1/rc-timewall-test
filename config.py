# Configurações do projeto rc-timewall-test
from pathlib import Path

# Raiz do projeto: todos os caminhos derivam daqui, os scripts rodam de qualquer pasta
BASE_DIR = Path(__file__).resolve().parent

# Navegador
HEADLESS = False           # False = navegador visível para login manual
SLOW_MO = 500              # Atraso entre ações (ms)
TIMEOUT = 30000            # Timeout padrão (ms)

# URLs
TIMEWALL_URL = "https://rollercoin.com/pt/iframe?code=timewall&content_type=offers"
LOGIN_URL = "https://rollercoin.com/pt/sign-in"
GAME_URL = "https://rollercoin.com/pt/game"
TASKWALL_URL = "https://rollercoin.com/pt/taskwall"
TASKWALL_LIST_URL = TASKWALL_URL + "/task-list"
TIMEWALL_DOMAIN = "timewall.io"   # domínio do conteúdo do iframe

# Diretórios de artefatos (absolutos)
ARTIFACTS_DIR = str(BASE_DIR / "artifacts")
SCREENSHOTS_DIR = str(BASE_DIR / "artifacts" / "screenshots")
VIDEOS_DIR = str(BASE_DIR / "artifacts" / "videos")
TRACES_DIR = str(BASE_DIR / "artifacts" / "traces")

# Sessão de login salva (cookies reais): ignorada pelo git, nunca commitar
STORAGE_STATE_PATH = str(BASE_DIR / "artifacts" / "storage_state.json")

# Seletores do iframe do timewall (timewall.io/featured), confirmados em
# artifacts/screenshots/iframe_mapping.json (2026-12-16). Só para leitura: nunca clicar.
SELECTORS = {
    # Bloco de clicks (anúncio pago por visualização)
    "click_card": ".click-campaign-card",
    "click_title": ".click-campaign-card .click-title",
    "click_campaign_id": ".click-campaign-card .clickAdId",
    "click_reward": ".click-campaign-card .click-rate-text",
    "click_duration": ".click-campaign-card .clickTimer",
    "click_view_button": ".click-campaign-card a.click-view-btn",
    "clicks_unavailable": ".clicks-not-available",
    # Carrosséis da página featured
    "carousel_section": ".carousel-section",
    "carousel_title": ".carousel-section .carousel-title",
    "survey_card": ".featured-survey-card",
    "survey_points": ".featured-survey-card-points-value",
    "survey_time": ".featured-survey-card-time",
    "game_card": ".featured-game-card",
    "game_title": ".featured-game-card-title",
    "game_points": ".featured-game-card-points",
    "task_card": ".featured-task-card",
    "task_title": ".featured-task-card-title",
    "task_points": ".featured-task-card-points",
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