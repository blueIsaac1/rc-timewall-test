# Rollercoin Timewall Automation Project

## Project Goal
Evaluate the feasibility of automating the Rollercoin timewall (`https://rollercoin.com/pt/iframe?code=timewall&content_type=offers`) using Playwright/Selenium, strictly for educational and local purposes.

## Current Status (as of last run)
- **Project directory:** `C:\Users\Isaac\Desktop\cline\rollercoin-timewall-eval`
- **Language/Framework:** Python + Playwright v1.66.0
- **Last exploration:** Iframe-based timewall access with session-based login

## Project Structure
```
rollercoin-timewall-eval/
├── config.py                    # Core configuration (HEADLESS, URLs, timeouts, selectors)
├── requirements.txt             # Python dependencies
├── .gitignore                  # Git ignore rules
├── artifacts/                  # Generated screenshots, videos, traces, HTML snapshots
├── tests/                      # Python test scripts
│   ├── __init__.py
│   ├── test_timewall_with_session.py    # Login + session save (working)
│   ├── test_timewall_map.py             # DOM mapping on game page
│   ├── test_timewall_taskwall.py        # Navigation to /pt/taskwall
│   ├── test_pof_click_offer.py          # Click offer → external site (CPX Research)
│   ├── test_iframe_exploration.py       # **CORRUPTED - needs rewrite**
│   ├── analyze_taskwall.py              # HTML analysis of taskwall
│   ├── test_taskwall_routes.py          # Network route analysis
│   └── test_timewall_phase2.py          # Initial login flow
├── relatorio_viabilidade.md         # Final viability report (in Portuguese)
└── context.md                      # **This file** — context for another IA
```

## Key Discoveries (from previous exploration)

| Discovery | Detail |
|-----------|--------|
| **URL redirection** | `https://rollercoin.com/pt/iframe?code=timewall&content_type=offers` redirects to `/pt/sign-in` before showing timewall |
| **Login required** | Email verification needed (`hayexpex@gmail.com` used for testing) |
| **Session persistence** | `storage_state.json` works — can reuse without re-logging in |
| **Timewall location** | Not at iframe URL directly — accessible via `/pt/taskwall` inside the game |
| **Click flow** | Clicking "VIEW"/"COMEÇAR" opens **external site** (CPX Research, Offerpal, etc.) |
| **Anti-bot/protection** | External providers handle validation; RollerCoin is an aggregator |
| **Iframes present** | 3+ iframes when timewall loads (including `verify.walletconnect.com`) |
| **Network calls** | 473+ requests on offerwall load; tracking API: `offerwalltracking.tokenstorm.com/api/event` |

## Critical Finding: Iframe vs Direct Access
The timewall **is** an iframe within RollerCoin, but:
1. The iframe URL redirects to login page first
2. After login, the iframe content is served from RollerCoin's domain
3. The actual offers come from **third-party providers** (CPX Research, etc.)
4. Clicking an offer opens the provider's site in a new tab/window

## What Still Needs Exploration
- [ ] Clean iframe exploration script (current `test_iframe_exploration.py` is corrupted)
- [ ] Capture iframe HTML and DOM structure after login
- [ ] Map all iframes and their sources
- [ ] Identify stable selectors inside the iframe
- [ ] Test if any offer can be automated purely within the iframe (without external site)

## Existing Working Scripts
- `test_timewall_with_session.py` — Login, save session, navigate to game page ✅
- `test_timewall_taskwall.py` — Access `/pt/taskwall` with session ✅
- `test_pof_click_offer.py` — Click offer → open external provider ✅

## How to Run (from scratch)
```bash
# 1. Install dependencies
pip install playwright
python -m playwright install chromium

# 2. Run with session (uses saved login)
python tests/test_timewall_with_session.py

# 3. Or run iframe exploration (needs rewrite)
python tests/test_iframe_exploration.py
```

## Login Credentials Used
- **Email:** `hayexpex@gmail.com`
- **Method:** Manual login via verification code sent to email
- **Session saved:** `artifacts/storage_state.json` enables skip-login runs

## Next Steps (for another IA)
1. **Rewrite `test_iframe_exploration.py`** from scratch in small parts (avoid the corruption issue)
2. **Run it after login** with `storage_state.json` already present
3. **Capture iframe URLs, HTML, and selectors**
4. **Determine if full automation is feasible** or if external provider interaction is mandatory

## Limitations & Warnings
- ⚠️ **Educational only** — respect RollerCoin's ToS
- ⚠️ Offers come from external providers — automation within iframe may not credit rewards
- ⚠️ Anti-bot measures may block automated interactions
- ⚠️ Site structure may change over time

## Git Commands (to finish)
```bash
git add .
git commit -m "feat: complete timewall exploration framework with Playwright Python"
git push origin main
```