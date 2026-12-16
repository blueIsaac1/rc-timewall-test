# rc-timewall-test

Exploração com Playwright (Python) do taskwall/timewall do RollerCoin, só com conta de teste e para estudo.

## Escopo e limites

- **Pode:** abrir as páginas com a sessão salva, mapear a estrutura (frames, abas, ofertas, botões e seletores), salvar o HTML e screenshots, e registrar a rede sem dados sensíveis.
- **Não pode:**
  - Clicar em VIEW/COMEÇAR/CLAIM nem completar ofertas. As ofertas do timewall são visualizações pagas por anunciantes, e clique automatizado seria tráfego falso.
  - Automatizar provedores externos, como o CPX Research.
  - Fazer qualquer uso em conta de produção.

O relatório de viabilidade, em [relatorio_viabilidade.md](relatorio_viabilidade.md), concluiu que a automação completa é inviável, porque o crédito depende de provedores externos. O projeto segue como inspetor da estrutura.

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

## Sessão de login

1. Rode `python tests/test_timewall_with_session.py`. O navegador abre visível: faça o login com o código que chega por e-mail e aperte ENTER no terminal.
2. A sessão fica salva em `artifacts/storage_state.json`, que está ignorado pelo git (`storage_state*`). **Nunca commitar.** O arquivo tem cookies e token reais.
3. O token expira. Se um script avisar "Sessão expirada", repita o passo 1.

## Scripts

| Script | Fase | O que faz |
|--------|------|-----------|
| `tests/test_timewall_with_session.py` | 2c | Login manual e gravação da sessão |
| `tests/test_timewall_phase2.py` | 2 | Login manual e mapeamento inicial |
| `tests/test_timewall_map.py` | 2b | Mapa do DOM da página do jogo |
| `tests/test_timewall_taskwall.py` | 3 | Taskwall com a sessão: botões e estrutura |
| `tests/test_taskwall_routes.py` | 3b | Rotas do taskwall e rede |
| `tests/test_pof_click_offer.py` | 4 | Legado: prova de conceito que clicava em oferta (fora do escopo, não evoluir) |
| `tests/test_iframe_exploration.py` | 5 | Mapeia a página featured do iframe do timewall.io, só lendo |
| `tests/test_timewall_sections.py` | 6 | **Atual:** mapeia /surveys, /tasks, /games, /clicks e /bonus-clicks, só lendo (nunca clica) |
| `tests/analyze_taskwall.py` | — | Análise offline do HTML salvo |
| `tests/analyze_defenses.py` | — | Resumo offline das camadas de defesa vistas nos `*_mapping.json` |
| `tests/collect_timewall.py` | 7a | Coleta só leitura (featured, surveys, clicks/Turnstile, bônus, history, submissions, textos e termos) em `artifacts/collect/runs/`; `--every N` (mín. 30 min) |
| `tests/collect_to_csv.py` | 7a | Consolida as coletas em CSVs em `artifacts/collect/csv/` |

Os arquivos `tests/*.py` são scripts de exploração, não testes do pytest. Rode cada um com `python tests/<script>.py`, de qualquer pasta, porque os caminhos vêm do `config.py`.

## Artefatos

| Caminho | Conteúdo | No git? |
|---------|----------|---------|
| `artifacts/screenshots/` | PNG, HTML e JSON de cada fase (ex.: `iframe_mapping.json`) | sim, menos o `iframe_content.html` (tem CSRF/JWT) |
| `artifacts/videos/` | Vídeos das execuções | não |
| `artifacts/traces/` | Traces do Playwright (`playwright show-trace <zip>`) | não |
| `artifacts/storage_state.json` | Sessão de login | **nunca** |
| `artifacts/collect/` | Coletas da Fase 7a (inclui seu histórico de ganhos) | não, só local |

## Estrutura

```
rc-timewall-test/
├── config.py               # URLs, caminhos absolutos, seletores, timeouts
├── tests/
│   ├── helpers/session.py  # open_context / close_context / session_expired
│   ├── helpers/timewall.py # sanitize_url / list_buttons / network_collector
│   ├── helpers/selectors.py
│   └── test_*.py           # scripts por fase
├── artifacts/
├── context.md              # contexto para continuação
└── relatorio_viabilidade.md
```
