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
| `tests/test_iframe_exploration.py` | 5 | 🆕 reescrito, aguarda a 1ª rodada com sessão válida | Mapeia o iframe do timewall.io só lendo e grava `artifacts/screenshots/iframe_mapping.json` |
| `tests/analyze_taskwall.py` | — | ✅ | Analisa o HTML salvo do taskwall |

Código comum: `config.py` (caminhos absolutos a partir da raiz, URLs, seletores) e `tests/helpers/session.py` (`open_context`, `close_context`, `ensure_dirs`, `session_expired`).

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

## 🔐 Sessão
- Fica em `artifacts/storage_state.json`, ignorada pelo git (`storage_state*`). **Nunca commitar.** Tem cookies e token reais.
- O token de acesso fica no localStorage (`token`/`refreshToken`) e expira. Em 2026-12-16 a sessão trazida da outra máquina já estava expirada: a Fase 5 parou no redirect para `/sign-in`.
- Renovar: `python tests/test_timewall_with_session.py`. O login é manual, com o código por e-mail, e depois é preciso apertar ENTER no terminal.

## 🚧 Limites do projeto
- Sem clique em VIEW/COMEÇAR/CLAIM no iframe. As ofertas do timewall são visualizações pagas por anunciantes, e clique automatizado seria tráfego falso.
- Sem automação de provedores externos (CPX Research etc.).
- A rede é registrada sem corpo, sem headers e sem valores de query string.

## 💡 Próximos passos
1. Renovar a sessão (`test_timewall_with_session.py`).
2. Rodar `python tests/test_iframe_exploration.py` e revisar `iframe_mapping.json` (ofertas, abas, botões, seletores, rede).
3. Atualizar `config.SELECTORS` e `tests/helpers/selectors.py` só com os seletores confirmados (`found: true`).
4. Documentar no `relatorio_viabilidade.md` a estrutura do iframe: tipos de oferta, campos e endpoints de leitura.

## 📜 Histórico
1. **Fase 1:** setup do Playwright. O iframe redireciona para o login.
2. **Fase 2:** login manual com a conta de teste e sessão salva.
3. **Fase 3:** `/pt/taskwall`, com a estrutura das ofertas e das rotas.
4. **Fase 4:** clique em COMEÇAR abre o CPX Research numa nova aba (prova de conceito antiga).
5. **Fase 5:** o script original estava corrompido. Foi reescrito em 2026-12-16 como mapeador só de leitura e aguarda sessão válida.

## 🛠️ Comandos
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium

python tests/test_timewall_with_session.py   # renova o login
python tests/test_iframe_exploration.py      # Fase 5 (só leitura)
```
