# 📊 Relatório de Viabilidade — Automação do Timewall RollerCoin

**Projeto:** `rollercoin-timewall-eval`
**Ferramenta:** Playwright (Python v1.66.0)
**Local:** `rc-timewall-test/` (raiz deste repo)
**Objetivo:** Avaliar viabilidade de automatizar o timewall (offerwall) do RollerCoin para fins educacionais e locais

---

## 🎯 Resumo Executivo

| Item | Resultado |
|------|-----------|
| **Acesso ao timewall** | ✅ Possível (via login + sessão salva) |
| **URL do timewall** | `https://rollercoin.com/pt/taskwall` |
| **Login obrigatório** | ✅ Sim |
| **Clique em oferta funciona** | ✅ Sim — abre site externo (CPX Research) |
| **Recompensa creditada automaticamente** | ❌ Não — depende de verificação externa |
| **Iframe do timewall** | `timewall.io` dentro de `rollercoin.com/pt/iframe`; mapeado só lendo (Fases 5 e 6) |
| **Anti-bot detectado** | ✅ Confirmado: Cloudflare (desafio JS e Turnstile), Verisoul, reCAPTCHA e coleta de comportamento |
| **Abas Clicks** | 🔒 A listagem exige o Turnstile ("Confirme que é humano") antes de aparecer; automação fora do escopo (anúncio pago) |
| **Viabilidade de automação completa** | 🔴 **Baixa** (exige interação em site de terceiros) |


---

## 🏗️ Estrutura do Projeto

```
rollercoin-timewall-eval/
├── config.py                    # Configurações e seletores
├── requirements.txt             # Dependências Python
├── .gitignore                   # Arquivos ignorados
├── relatorio_viabilidade.md     # Este relatório
├── tests/
│   ├── test_timewall_exploration.py    # Fase 1: setup inicial
│   ├── test_timewall_phase2.py         # Fase 2: login manual
│   ├── test_timewall_map.py            # Fase 2b: mapeamento seletores
│   ├── test_timewall_with_session.py   # Fase 2c: sessão salva (storage_state)
│   ├── test_taskwall_routes.py         # Fase 3b: rotas internas
│   ├── test_pof_click_offer.py         # Fase 4: prova de conceito (clique)
│   ├── analyze_taskwall.py             # Análise de HTML
│   └── helpers/
│       └── selectors.py              # Seletores mapeados
├── artifacts/
│   ├── screenshots/            # 28 screenshots capturados
│   ├── traces/                 # 5 traces do Playwright
│   ├── videos/                 # 3 vídeos de execução
│   └── storage_state.json      # Sessão de login salva (reusável)
```

---

## 🔍 Descobertas Técnicas

### 1. Fluxo de Autenticação

O RollerCoin exige login obrigatório para acessar o timewall. O fluxo é:

1. Acessar `https://rollercoin.com/pt/iframe?code=timewall&content_type=offers`
2. Redirecionamento automático para `https://rollercoin.com/pt/sign-in`

---

## ⚠️ Barreiras para Automação

### 1. 🔴 Bloqueador Principal: Site de Terceiros

O clique em uma oferta **não acontece dentro do RollerCoin**. Ele abre um site externo (ex: CPX Research, Tokenstorm, etc.). Isso significa que:

- A automação precisaria controlar navegadores em domínios externos
- Cada provedor de oferta tem sua própria interface e proteções
- Não há controle sobre se a recompensa será creditada

### 2. 🟡 Login Obrigatório

- Exige credenciais válidas do RollerCoin
- Exige verificação por email (código temporário)
- Não há acesso anônimo/convidado ao timewall

### 3. 🟡 Proteções Potenciais

- Iframe `verify.walletconnect.com` detectado
- Tracking de eventos via `tokenstorm.com`
- Possível fingerprinting e detecção de automação

### 4. 🟡 Recompensa Não Garantida

Mesmo completando a oferta no site externo, a recompensa em RLT só é creditada após validação do provedor externo — processo fora do controle da automação.

---

## ✅ O Que É Possível Automatizar

| Tarefa | Viabilidade | Observações |
|--------|-------------|-------------|
| Fazer login e salvar sessão | ✅ Alta | `storage_state.json` funciona |
| Navegar para o taskwall | ✅ Alta | URL direta funciona |
| Listar ofertas disponíveis | ✅ Alta | Botões "COMEÇAR"/"CLAIM" detectáveis |
| Clicar em uma oferta | ✅ Alta | Abre site externo automaticamente |
| Completar oferta externamente | 🔴 Baixa | Depende do provedor (CPX, etc.) |
| Verificar crédito de recompensa | 🔴 Baixa | Validação externa, não controlável |

---

## 📄 Recomendações

### Para fins educacionais (locais):

1. **Use o `storage_state.json`** para evitar fazer login toda vez
2. **Navegue para `https://rollercoin.com/pt/taskwall/task-list`** para listar ofertas
3. **Use seletores `:has-text('COMEÇAR')` ou `:has-text('CLAIM')`** para encontrar botões de oferta
4. **Esteja ciente de que o clique abrirá sites externos** — não espere automação completa dentro do RollerCoin

### Código de exemplo (mínimo):

```python
from playwright.sync_api import sync_playwright
from config import STORAGE_STATE_PATH, TASKWALL_LIST_URL, HEADLESS, SLOW_MO

with sync_playwright() as p:
    browser = p.chromium.launch(headless=HEADLESS, slow_mo=SLOW_MO)
    context = browser.new_context(storage_state=STORAGE_STATE_PATH)
    page = context.new_page()
    page.goto(TASKWALL_LIST_URL)
    
    # Clica no primeiro botão "COMEÇAR"
    btn = page.locator(":has-text('COMEÇAR')").first
    btn.click()
    
    # Observa o que acontece (abre aba externa)
    browser.close()
```

---

## 🗺️ Estrutura do Timewall (Fases 5 e 6, 2026-12-16)

Mapeamento só de leitura: nenhuma oferta, botão ou captcha foi clicado ou resolvido. Os dados vêm de `artifacts/screenshots/iframe_mapping.json` e de `timewall_<secao>_mapping.json`.

| Seção | Card | Itens | O que cada item mostra | Defesas na página |
|-------|------|-------|------------------------|-------------------|
| `/featured` | carrosséis + bloco de click | 15 surveys, 30 tasks, 15 games, 1 click | resumo das demais seções | Cloudflare (desafio JS), Verisoul, comportamento, sessão |
| `/surveys` | `.featured-survey-card` | 53 | recompensa (ex.: 0,31–0,58 RLT), duração (6–21 min), selo BEST, "Start Survey" | reCAPTCHA, Verisoul, comportamento |
| `/tasks` | `.task-card` | 50 | título da oferta, tempo estimado, prazo de crédito (1 h a 6 dias), recompensa (ex.: 0,09–0,25 RLT); filtros multiselect | reCAPTCHA, Verisoul, comportamento |
| `/games` | `.featured-game-card` | 12 | nome do jogo, recompensa (ex.: 28–113 RLT), filtro de plataforma (rádio) | reCAPTCHA, Verisoul, comportamento |
| `/clicks` | — | — | **listagem bloqueada pelo Turnstile** até a pessoa confirmar que é humana | **Turnstile + desafio JS do Cloudflare**, reCAPTCHA, Verisoul, comportamento |
| `/bonus-clicks` | card único | 1 | bônus a cada 2 h, liberado só após um mínimo de ganhos nos últimos 7 dias (barra de progresso, ex.: 12%) | reCAPTCHA, Verisoul, comportamento |

**Leituras principais**
- Surveys, tasks e games levam a provedores externos ("Start Survey"/"Start Offer"/"EARN"). A recompensa depende de o provedor validar a conclusão, como já tinha aparecido no CPX (Fase 4).
- As tasks informam prazo de crédito de até 6 dias, o que confirma que a validação é **atrasada** e feita do lado do provedor.
- `/clicks` é a única seção com Turnstile antes da listagem: o timewall coloca a barreira mais forte justamente na oferta de anúncio pago por visualização. Neste projeto, as abas de click ficaram só na leitura da página aberta; o fluxo de clique e validação não foi analisado.
- Endpoints de leitura vistos (sem corpo nem parâmetros): `ajax.timewall.io` (`campaigns`, `wallet`, `gifts/has-gift`, `mailbox/*`, `special-tasks/access`) e `api.timewall.io/get-surveys`.
- Resumo por camada e por seção: `python tests/analyze_defenses.py` → `artifacts/screenshots/defenses_summary.json`.

---

## 📜 O que os Termos de Serviço Dizem (coletado em 2026-12-16)

Trechos de `timewall.io/termsofservice`, coletados pela Fase 7a (texto completo local em `artifacts/collect/pages/termsofservice.txt`):

- "You must not use bots, auto-clickers, or external scripts anywhere on the website."
- "You must not use any VPN/Proxy to register for TimeWall, or use a VPN/Proxy whilst inside of TimeWall to perform tasks."
- "You must not use multiple devices or browser emulators" / "You must not create multiple accounts."
- "TimeWall may apply chargebacks to your account if an advertiser rejects leads due to fraud, false information, or any reason whatsoever."
- "You understand that cheating our system will result in your account being disabled, with all earnings removed, with no second chances or warnings."
- "You must not [...] reverse engineer or attempt to extract the source code of any software."

**Implicações:**
- Os termos proíbem explicitamente bots, auto-clickers e scripts externos em qualquer parte do site, e preveem estorno (chargeback) quando o anunciante rejeita o lead.
- A regra vale também para este estudo. **Mesmo só lendo, os scripts deste repo são "external scripts" no site** e põem a conta de teste em risco. Por isso a coleta é de baixa frequência (mínimo de 30 min), roda numa conta de teste e serve só para estudo.
- **Bônus (`/bonus-clicks`):** a cada 2 h, exige pelo menos 0,16 RLT ganhos nos últimos 7 dias (sem contar bônus) e paga 0,07% desses ganhos, com mínimo de 0,003 e máximo de 1,6 RLT.
- **`/history`** mostra cada crédito com início, aprovação, status e CompletionID. Os clicks e o daily streak aparecem aprovados na hora; as tasks têm fluxo de aprovação com os status Pending, Approved, Rejected, Rejected by the Advertiser e Disputed.

---

## 🛡️ Como a Proteção Funciona

Esta seção descreve, no nível conceitual, como sites de clique pago e offerwalls costumam separar uma pessoa de um robô. Ela liga cada camada ao que o mapeamento só de leitura observou na rede do timewall (Fases 5 e 6, 2026-12-16). O fluxo específico de clique e validação do timewall **não** foi analisado, porque está fora do escopo do estudo.

### 1. Fluxo típico de clique pago
- **Emissão:** o clique gera no servidor um registro ou token de uso único, ligado ao usuário, à campanha, ao IP e ao horário.
- **Temporizador:** a contagem regressiva na tela é só visual. A conferência real é no servidor: o tempo entre a emissão e o resgate precisa ser maior ou igual à duração. Costuma haver também checagens de carregamento da aba do anúncio, de foco da aba (Page Visibility API) e, às vezes, um captcha.
- **Resgate:** o token só vale uma vez, há limites por usuário, IP e campanha, teto diário e remoção de duplicidade.
- **Princípio:** o navegador é considerado não confiável; quem decide é o servidor.

### 2. Camadas de detecção x o que foi observado

| Camada | O que observa | Observado no timewall |
|--------|---------------|-----------------------|
| Borda (Cloudflare Bot Management) | Impressão digital TLS e HTTP/2, desafio em JS, reputação do IP, nota de bot | ✅ `/cdn-cgi/challenge-platform` (jsd) e `/cdn-cgi/rum` |
| Dispositivo e conta (Verisoul) | Impressão digital do aparelho, multi-conta, VPN/proxy/emulador, contas ligadas | ✅ `POST timewall.io/users/verisoul-auth` |
| Comportamento | Trajetória do mouse, distribuição de tempos, rolagem, foco e troca de aba | ✅ `v2.timewall.io` (`bhve.js`, `/collect`, `/s/c`) |
| Sessão no servidor | Validade da sessão a cada página | ✅ `timewall.io/users/session-check` |
| Captcha | Desafio explícito ao usuário | ✅ reCAPTCHA em todas as seções; **Turnstile** bloqueando a listagem da `/clicks` |
| Depois do fato | Qualidade das conversões, estornos, banimento em lote | ➖ não aparece na rede (é processado depois) |

A classificação sai automaticamente nas rodadas: cada `*_mapping.json` traz a chave `defenses`, e `python tests/analyze_defenses.py` consolida tudo em `artifacts/screenshots/defenses_summary.json`.

### 3. Por que isso inviabiliza a automação
- A decisão é **estatística e atrasada**: "funcionou hoje" não quer dizer que não foi marcado. Estorno de recompensa e banimento costumam vir em lote, dias depois.
- As camadas se somam: passar pela borda não adianta se o aparelho, a conta ou o comportamento destoam.
- Para o anunciante, clique automatizado é visualização paga sem ninguém ver, ou seja, fraude de clique. Por isso a automação das abas Clicks está fora do escopo deste projeto.

### 4. Aplicação em Observabilidade/SRE
- **Métricas:** taxa de desafios resolvidos, distribuição da nota de bot, diversidade de impressões digitais TLS por IP e intervalos entre requisições regulares demais (desvio-padrão perto de zero).
- **Alertas:** pico de requisições de um mesmo ASN ou de data center, várias contas no mesmo aparelho ou IP, sessão sem eventos de interação e endpoint de resgate chamado sem a etapa anterior.
- **Arquitetura:** limite de requisições e checagens no servidor (cliente nunca confiável), token de uso único com prazo curto e WAF na borda com a nota de bot exposta nos logs.

---

## ⚖️ Aviso Legal

Este projeto foi desenvolvido **estritamente para fins educacionais e locais**. O usuário é responsável por:

- Respeitar os Termos de Serviço do RollerCoin
- Não violar políticas dos provedores de oferta externos (CPX Research, etc.)
- Não usar automação para fraudar recompensas
- Usar apenas contas próprias e autorizadas

A automação de interações com sites de terceiros (como CPX Research) pode violar seus Termos de Serviço individualmente.

---

## 📁 Arquivos Principais Gerados

| Arquivo | Descrição |
|---------|-----------|
| `artifacts/storage_state.json` | Sessão de login salva (reusável) |
| `artifacts/screenshots/pof_results.json` | Resultados da prova de conceito |
| `artifacts/screenshots/mapping_results_routes.json` | Mapeamento de rotas e botões |
| `artifacts/traces/trace_pof.zip` | Trace detalhado do clique em oferta |
| `artifacts/videos/page@*.webm` | Vídeos de execução |

---

## 🔄 Próximos Passos (Opcional)

Se desejar continuar a exploração:

1. Testar se o `storage_state.json` persiste entre execuções (login não necessário)
2. Investigar se há API direta do RollerCoin para listar/criar ofertas (inspecionar requisições XHR)
3. Testar detecção anti-bot executando em modo headless vs headful
4. Mapear o fluxo completo de uma oferta específica (clique → site externo → conclusão → crédito)

---

**Fim do relatório**
3. Login com credenciais + verificação por email (código temporário)
4. Após login, redirecionamento para `https://rollercoin.com/pt/game`
5. Sessão salva em `storage_state.json` (16KB) — pode ser reusada

**Método de login:** Email + código temporário enviado por email (2FA por email)

### 2. Estrutura do Timewall (Taskwall)

O timewall não é uma página estática — é uma SPA (React) com rotas dinâmicas:

| Rota | Descrição | Botões | Ofertas visíveis |
|------|-----------|--------|------------------|
| `/pt/taskwall` | Página principal | 16 | Carregadas dinamicamente |
| `/pt/taskwall/task-list` | Lista de tarefas | 16 | 10× "COMEÇAR" |
| `/pt/taskwall/all-tasks` | Todas as tarefas | 8 | 13× "CLAIM" |
| `/pt/taskwall/all-surveys` | Todas as pesquisas | 17 | 13× "CLAIM" |
| `/pt/taskwall/leaderboard` | Ranking | — | — |
| `/pt/taskwall/my-taskwall` | Minhas tarefas | — | — |
| `/pt/taskwall/how-it-works` | Como funciona | — | — |
| `/pt/taskwall/lootboxes` | Loot boxes | — | — |

### 3. Prova de Conceito — Clique em Oferta

Ao clicar em um botão "COMEÇAR" na task-list:

```
Evento detectado: Nova aba aberta
URL externa: https://offers.cpx-research.com/index.php?app_id=9855&...
Provedor: CPX Research (site de pesquisas de terceiros)
```

**Detalhes técnicos:**
- 473 requisições de rede capturadas
- 58 requisições relacionadas a ofertas
- Tracking API: `offerwalltracking.tokenstorm.com/api/event?eventName=offer_impression&offerId=...&providerId=...`
- 3 frames detectados (incluindo `verify.walletconnect.com`)
- Nenhum modal interno — navegador redireciona para site externo

### 4. Botões Identificados na Taskwall

| Seletor | Contagem | Descrição |
|---------|----------|-----------|
| `.payout-button` | 5-6 | Botões de resgate de recompensa |
| `.offers-list-header-button` | 4 | Filtros de categoria de oferta |
| `:has-text('COMEÇAR')` | 10 | Botões para iniciar ofertas |
| `:has-text('CLAIM')` | 13 | Botões para reivindicar recompensa |
| `:has-text('COMPLETAR')` | 14 | Botões para completar tarefa |
| `.show-more-button` | 1 | Carregar mais ofertas |
| `.roller-button.default.cyan.quest-btn` | 1 | Botão "GET" no header |

---