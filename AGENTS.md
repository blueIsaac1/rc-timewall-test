# Instruções para agentes — rc-timewall-test

Exploração com Playwright do timewall do RollerCoin, só com conta de teste e para estudo. Leia o `README.md` e o `context.md` antes de começar.

## Escopo (obrigatório)
- Só leitura: mapear frames, abas, ofertas, botões, seletores e rede.
- **Não** gerar `click()`, `fill()` ou `press()` em ofertas do iframe (VIEW/COMEÇAR/CLAIM), nem automatizar provedores externos (CPX Research etc.).
- **Não** evoluir o `tests/test_pof_click_offer.py`, que é legado.
- Rede: registrar método, host, caminho, nomes dos parâmetros, status e tipo, sem corpo, sem headers e sem valores de query string.

## Código
- Caminhos e URLs vêm só do `config.py` (`BASE_DIR`, `SCREENSHOTS_DIR`, `STORAGE_STATE_PATH`, `TIMEWALL_URL` etc.). Não usar caminho relativo nem caminho de máquina.
- Abrir o navegador com `tests/helpers/session.py` (`open_context`/`close_context`) e checar `session_expired(page)` depois do `goto`.
- Os scripts em `tests/` são de exploração, rodados com `python tests/<script>.py`, não pelo pytest.
- Seletor só entra em `config.SELECTORS`/`tests/helpers/selectors.py` depois de confirmado num `*_mapping.json`.

## Segurança
- `artifacts/storage_state.json` (e qualquer `storage_state*`) **nunca** vai para o git. Tem cookies e token reais.
- Não copiar token, cookie nem e-mail da conta para documentação.
- Vídeos, traces e `artifacts/screenshots/iframe_content.html` (tem CSRF e JWT da sessão) ficam fora do git. Antes de commitar um HTML novo, procure tokens nele.

## Ambiente
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

## Commits
Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`). Push só quando o dono pedir.
