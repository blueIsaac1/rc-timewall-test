# rc-timewall-test — Contexto para continuação

Exploração com Playwright do taskwall/timewall do RollerCoin, só com conta de teste e para estudo.
Escopo atual: **mapear o iframe do timewall.io, só lendo** (sem clicar em ofertas e sem automatizar provedores externos como o CPX).

## 🧪 Scripts e status

| Script | Fase | Status | O que faz |
|--------|------|--------|-----------|
| `tests/test_timewall_phase2.py` | 2 | ✅ | Login manual e mapeamento inicial |
| `tests/test_timewall_with_session.py` | 2c | ✅ | Login manual (código por e-mail) e grava `artifacts/storage_state.json` |
| `tests/test_timewall_map.py` | 2b | ✅ | Mapeia o DOM da página do jogo |
| `tests/test_timewall_taskwall.py` | 3 | ✅ | Abre `/pt/taskwall` com a sessão e mapeia os botões |
| `tests/test_taskwall_routes.py` | 3b | ✅ | Percorre as rotas do taskwall e a rede |
| `tests/test_pof_click_offer.py` | 4 | ✅ legado | Prova de conceito antiga: clica em COMEÇAR e registra a aba do CPX (fora do escopo atual, não evoluir) |
| `tests/test_iframe_exploration.py` | 5 | ✅ validado ao vivo em 2026-12-16 | Mapeia o iframe do timewall.io só lendo e grava `artifacts/screenshots/iframe_mapping.json` |
| `tests/test_timewall_sections.py` | 6 | ✅ validado ao vivo em 2026-12-16 (5 seções) | Mapeia /surveys, /tasks, /games, /clicks e /bonus-clicks só lendo e grava `timewall_<secao>_mapping.json`; nas abas de click, só a listagem (sem clique e sem analisar o fluxo de validação) |

| `tests/analyze_taskwall.py` | — | ✅ | Analisa o HTML salvo do taskwall |

| `tests/collect_timewall.py` | 7a | ✅ 1ª coleta em 2026-12-16 | Coleta só leitura de 11 páginas em `artifacts/collect/runs/` (fora do git), sem token, uid ou link completo |

| `tests/collect_to_csv.py` | 7a | ✅ | CSVs para análise em `artifacts/collect/csv/` |

| `tests/analyze_defenses.py` | — | ✅ | Consolida as camadas de defesa (chave `defenses` dos `*_mapping.json`) em `defenses_summary.json` |

Código comum: `config.py` (caminhos absolutos a partir da raiz, URLs, seletores) e `tests/helpers/session.py` (`open_context`, `close_context`, `ensure_dirs`, `session_expired`) e `tests/helpers/timewall.py` (`sanitize_url`, `wait_timewall_frame`, `list_buttons`, `network_collector`).

## 🔍 Descobertas Críticas (Máximo de Contexto)

### 1. Fluxo de Acesso ao Timewall
```
URL direta:  https://rollercoin.com/pt/iframe?code=timewall&content_type=offers
↓ (redireciona para login)
https://rollercoin.com/pt/sign-in?code=timewall&content_type=offers
↓ (login manual com código)
https://rollercoin.com/pt/game          ← página principal do jogo
↓ (navegar até o menu/links)
https://rollercoin.com/pt/taskwall      ← taskwall acessível DENTRO do jogo
```

### 2. Estrutura do Timewall (Após Login)
- O timewall **é um iframe** dentro da página do RollerCoin
- Após login, o iframe carrega ofertas de **provedores externos**
- São encontradas **3+ iframes** na página (incluindo `verify.walletconnect.com`)
- O conteúdo principal das ofertas vem de domínios como:
  - `offers.cpx-research.com`
  - `offers.cpx-interactive.com`
  - Outros provedores de "offerwall"

### 3. Fluxo de Clique em Oferta
```
1. Usuário vê lista de ofertas no taskwall
2. Clica em "COMEÇAR" ou "VIEW" em uma oferta
3. → Nova aba é aberta com o provedor externo (ex: CPX Research)
4. Usuário completa a ação no site externo (pesquisa, cadastro, etc.)
5. → Retorna ao RollerCoin e a recompensa é creditada (se completar)
```

**Importante:** A automação **dentro do iframe do RollerCoin sozinha não crédita a recompensa**, pois a validação acontece no site do provedor externo.

### 4. Rede e Requisições (473+ requests no load)
- Tracking API: `offerwalltracking.tokenstorm.com/api/event`
- Parâmetros enviados: `offerId`, `providerId`, `userId`, `ip`, `timestamp`
- Endpoints de oferta: variam por provedor (CPX, Offerpal, etc.)
- Headers importantes: `x-offerwall-id`, `x-csrf-token`, cookies de sessão

### 5. Seletores Encontrados (Após Login no Taskwall)

| Seletor | Encontrado? | Observação |
|---------|-------------|------------|
| `button:has-text('COMEÇAR')` | ✅ Sim | Principal CTA das ofertas |
| `button:has-text('Ver')` | ❌ Não | Não encontrado na estrutura atual |
| `.offer-card` | ✅ Sim | Cards das ofertas |
| `.payout-button` | ✅ Sim | Botões de retirar recompensa |
| `[data-testid='campaign-card']` | ❌ Não | Não existe nesse DOM |
| `text=5 sec` | ❌ Não | Temporizador varia por oferta |
| `.disclaimer` | ✅ Texto de termos presente |

### 6. Seletores do Iframe (Não testados profundamente)
Tentativas de capturar HTML do iframe interno retornaram estrutura mínima. Os seletores abaixo foram **planejados mas não verificados** em execução real:

```javascript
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

## 🧩 Iframe do timewall (Fase 5, 2026-12-16)
- Frame: `timewall.io/featured?iframe`, dentro de `rollercoin.com/pt/iframe`. App em jQuery + UIkit, com templates Handlebars.
- **Página featured:** bloco de click (Campaign ID, recompensa em RLT, duração em s, link VIEW com `target=_blank`) e 3 carrosséis: Surveys (15), Tasks (30) e Games (15).
- **Menu:** /featured, /buy-points, /surveys, /tasks, /clicks, /games, /bonus-clicks, /daily-streak, /ladder, /vip, /special-tasks, /history, /withdraw, /profiles, /mailbox.
- **Seletores confirmados:** os 18 de `config.SELECTORS` (click_*, carousel_*, survey_*, game_*, task_*).
- **Rede (leitura):**
  - `ajax.timewall.io`: campaigns, clicks, wallet, tasks/active-session, special-tasks/*, mailbox/*, gifts/has-gift.
  - `api.timewall.io`: get-surveys.
  - `timewall.io`: games/list e users/session-check.
- **Anti-bot presente:** Cloudflare challenge-platform (jsd), `users/verisoul-auth` (Verisoul, detecção de conta falsa/bot) e `v2.timewall.io` (`bhve.js`, `/collect`, `/s/c`, coleta de comportamento). Isso reforça a conclusão do relatório.
- O conteúdo carrega depois do networkidle: o script espera o click sair de "Loading Click..." e os placeholders de task sumirem antes de salvar.

## ⚠️ Termos do timewall
Os ToS proíbem "bots, auto-clickers, or external scripts anywhere on the website". Mesmo só lendo, estes scripts se enquadram, então use só a conta de teste e baixa frequência. Os trechos estão no relatório ("O que os Termos de Serviço Dizem").

## 🔐 Sessão
- Fica em `artifacts/storage_state.json`, ignorada pelo git (`storage_state*`). **Nunca commitar.** Tem cookies e token reais.
- O token de acesso fica no localStorage (`token`/`refreshToken`) e expira. Em 2026-12-16 a sessão trazida da outra máquina estava expirada e foi renovada no mesmo dia.
- O token dura cerca de 1 h. As Fases 5 e 6 regravam a sessão no fim de cada rodada válida (`close_context(..., save_state=True)`), para guardar o token renovado.

- Renovar: `python tests/test_timewall_with_session.py`. O login é manual, com o código por e-mail, e depois é preciso apertar ENTER no terminal.

## 🚧 Limites do projeto
- Sem clique em VIEW/COMEÇAR/CLAIM no iframe. As ofertas do timewall são visualizações pagas por anunciantes, e clique automatizado seria tráfego falso.
- Sem automação de provedores externos (CPX Research etc.).
- A rede é registrada sem corpo, sem headers e sem valores de query string.

## 💡 Próximos passos
1. Estudo de viabilidade concluído. O relatório tem a estrutura completa (seção "Estrutura do Timewall") e as camadas de proteção. A `/clicks` exige o Turnstile antes de mostrar a listagem, e a automação de click continua fora do escopo.

## 📜 Histórico
1. **Fase 1:** setup do Playwright. O iframe redireciona para o login.
2. **Fase 2:** login manual com a conta de teste e sessão salva.
3. **Fase 3:** `/pt/taskwall`, com a estrutura das ofertas e das rotas.
4. **Fase 4:** clique em COMEÇAR abre o CPX Research numa nova aba (prova de conceito antiga).
5. **Fase 5:** o script original estava corrompido. Foi reescrito em 2026-12-16 como mapeador só de leitura e validado ao vivo: 18 seletores confirmados e inventário de click, surveys, tasks e games.

## 🛠️ Comandos
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium

python tests/test_timewall_with_session.py   # renova o login
python tests/test_iframe_exploration.py      # Fase 5 (só leitura)
```
