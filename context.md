
## 🧪 Scripts Existente e Status

| Script | Status | O que faz |
|--------|--------|-----------|
| `test_timewall_with_session.py` | ✅ **Funcionando** | Login, salva `storage_state.json`, navega para `/pt/game` |
| `test_timewall_taskwall.py` | ✅ **Funcionando** | Acessa `/pt/taskwall` com sessão salva, mapeia botões |
| `test_pof_click_offer.py` | ✅ **Funcionando** | Clica em oferta → abre site externo (CPX Research) rastreia rede |
| `test_iframe_exploration.py` | ❌ **Corrompido** | Precisa ser reescrito do zero (problema de `try/except` mal formado) |
| `test_timewall_map.py` | ✅ **Funcionando** | Mapeia DOM da página principal do jogo |
| `test_taskwall_routes.py` | ✅ **Funcionando** | Analisa requisições de rede no taskwall |
| `analyze_taskwall.py` | ✅ **Funcionando** | Analisa HTML do taskwall em busca de padrões |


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
```
# Rollercoin Timewall Automation Project — Contexto Enriquecido

## 📁 Local Availability Note (IMPORTANTE)
As pastas **videos**, **traces** e o arquivo **storage_state.json** estarão disponíveis localmente em:
- C:\Users\Isaac\Desktop\cline\rollercoin-timewall-eval\artifacts\videos\
- C:\Users\Isaac\Desktop\cline\rollercoin-timewall-eval\artifacts\traces\
- C:\Users\Isaac\Desktop\cline\rollercoin-timewall-eval\artifacts\storage_state.json

Esses arquivos **precisam ser subidos manualmente para o Drive** ou outro armazenamento, pois não foram incluídos no commit do Git (estão no .gitignore). Após fazer o upload no Drive, informe o novo local para que outra IA possa acessar os traces e vídeos de execução.

---


## 🎯 Objetivo do Projeto
Avaliar a viabilidade de automatizar o timewall do Rollercoin (\https://rollercoin.com/pt/iframe?code=timewall&content_type=offers\) usando Playwright/Selenium, estritamente para fins educacionais e locais.

## 📂 Estrutura Completa do Projeto

`
rollercoin-timewall-eval/
├── config.py                    # Configurações core (HEADLESS, URLs, timeouts, seletores)
├── requirements.txt             # Dependências Python
├── .gitignore                   # Arquivos ignorados pelo Git (videos, traces, storage_state.json, artifacts/)
├── README.md                    # Visão geral rápida
├── context.md                   # **Este arquivo** — contexto para continuação
├── relatorio_viabilidade.md     # Relatório final de viabilidade (em português)
├── package.json                 # Configuração Node (se alguém quiser reescrever em JS)
├── artifacts/                   # 📸 Artefatos gerados (screenshots, videos, traces, HTMLs)
    ├── screenshots/             # Capturas de tela em cada etapa
    │   ├── 01_before_login.png
    │   ├── 02_after_login.png
    │   ├── 03_taskwall_loaded.png
    │   ├── 10_all-surveys_loaded.png
    │   ├── 11_pof_before_click.png
    │   ├── 12_pof_before_click_btn.png
    │   ├── 13_pof_after_click.png
    │   ├── 14_iframe_main_page.png
    │   ├── 15_iframe_content.png
    │   └── taskwall_snapshot.png
    ├── videos/                  # 📹 Vídeos de execução (Playwright record_video)
    │   ├── page@68d26cced521936bbd7adb431c977d04.webm
    │   ├── page@7ff67921a759f184385e4e85c68b19f5.webm
    │   └── page@538c1bb7a9a9ecc08981817f766b2744.webm
    ├── traces/                  # 🕸️ Traces completas do Playwright (para debug)
    │   ├── trace_phase2.zip       # 261 KB - trace do login + navegação
    │   ├── trace_pof.zip          # 11 MB - trace do clique em offer
    │   └── trace_routes.zip       # 27 MB - trace de rotas de rede
    └── html_snapshots/           # HTMLs capturados das páginas
        ├── page_snapshot.html
        ├── timewall_logged_snapshot.html
        ├── taskwall_snapshot.html
        ├── iframe_content.html
        └── pof_final_snapshot.html


## 🔐 Sessão e Login

| Item | Detalhe |
|------|---------|
| **Email usado** | hayexpex@gmail.com |
| **Método** | Login manual com código de verificação enviado por email |
| **Sessão salva** | artifacts/storage_state.json — permite rodar testes sem login novamente |
| **Como usar a sessão** | Os testes usam storage_state=STORAGE_STATE_PATH no context.new_context() |
| **Validade** | A sessão persiste enquanto o arquivo existir e o RollerCoin não invalidá-la |

**Para continuar:** Basta garantir que artifacts/storage_state.json está no lugar. Outra IA pode carregá-lo e pular o login completamente.

## 🚨 Limitações e Avisos Importantes

### ⚠️ Restrições Éticas e de ToS
- Este projeto destina-se **apenas para fins educacionais e locais**
- Nãose para fraudar recompensas ou violar Termos de Serviço do RollerCoin
- O RollerCoin pode banir contas que detectarem padrões automáticos

### ⚠️ Limitações Técnicas
- **Oferecedores externos:** As recompensas são creditadas por provedores terceiros (CPX Research, etc.), não pelo RollerCoin diretamente
- **Automação incompleta:** Clicar dentro do iframe do RollerCoin não garante recompensa — é necessário interagir no site externo
- **Anti-bot:** Provedores de offerwall têm suas próprias proteções contra bots (CAPTCHA, fingerprinting, rate limiting)
- **Iframes aninhados:** 3+ iframes dificultam o acesso direto ao conteúdo das ofertas
- **Estrutura mudança:** O RollerCoin pode alterar o DOM a qualquer momento, quebrando seletores

### ⚠️ O que Funciona vs O que Não Funciona
| Tarefa | Resultado |
|--------|-----------|
| Acessar taskwall com sessão salva | ✅ Funciona |
| Clicar em "COMEÇAR" em oferta | ✅ Abre nova aba/iframe externo |
| Capturar HTML do taskwall | ✅ Funciona |
| Rodar script puro dentro do iframe para completar oferta | ❌ **Não funciona** — depende de site externo |
| Automação completa (clicar e ganhar RLT automaticamente) | ❌ **Impossível** sem interação externa |

## 💡 Próximos Passos para Continuação (Outra IA)

1. **Ler `context.md`** para ter o contexto completo
2. **Reescrever `tests/test_iframe_exploration.py`** do zero em partes pequenas:
   - Parte 1: Setup + navegação + login
   - Parte 2: Detecção de iframes
   - Parte 3: Captura de HTML de cada iframe
   - Parte 4: Mapeamento de seletores dentro de cada iframe
   - Parte 5: Tentativa de interação (click, fill, etc.)
3. **Executar com `storage_state.json`** já presente para pular login
4. **Capturar traces** (`artifacts/traces/`) para analisar requisitos de validação
5. **Determinar viabilidade real**:
   - Se apenas iframe automation é possível (provavelmente NÃO)
   - Se é necessário integrar com APIs dos provedores externos
   - Se o projeto serve apenas como "inspector" de ofertas

### Para Subir no Drive
Após terminar, subir estes itens manualmente:
- `artifacts/videos/` — vídeos de execução (mostram o que aconteceu)
- `artifacts/traces/` — traces ZIP (para debug de rede e timings)
- `artifacts/storage_state.json` — sessão salva (pular login na próxima rodada)
- `relatorio_viabilidade.md` — relatório final em português

**Depois de subir no Drive, informe o novo local/paths para que outra IA saiba onde encontrar os artefatos.**

## 📜 Histórico de Execuções (Resumo)

1. **Fase 1:** Setup Playwright + navegação inicial → iframe redireciona para login
2. **Fase 2:** Login manual com `hayexpex@gmail.com` → sessão salva em `storage_state.json`
3. **Fase 3:** Navegação para `/pt/taskwall` → estrutura de ofertas identificada
4. **Fase 4:** Clique em "COMEÇAR" → abre nova aba/iframe externo (CPX Research)
5. **Fase 5:** Tentativa de iframe exploration → script corrompido, reescrita necessária
6. **Fase 6:** Análise de rede → 473+ requests, tracking API identificado
7. **Fase 7:** Relatório final → viabilidade baixa para automação completa, boa para inspeção

## 🛠️ Comandos Úteis para Continuação

```bash
# Rodar com sessão salva (pula login)
python tests/test_timewall_with_session.py

# Rodar análise de ofertas (clica e abre external)
python tests/test_pof_click_offer.py

# Rodar mapa de DOM (se precisar refrescar seletores)
python tests/test_timewall_map.py

# Instalar/atualizar dependências
pip install -r requirements.txt
python -m playwright install chromium

# Verificar status dos artefatos
ls -la artifacts/
ls -la artifacts/screenshots/
ls -la artifacts/videos/
ls -la artifacts/traces/
```
