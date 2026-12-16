"""
Fase 7a — Consolida os snapshots de artifacts/collect/runs/ em CSVs para análise (offline).

Gera em artifacts/collect/csv/:
- surveys.csv      : uma linha por survey por rodada (posição, id, recompensa, minutos, RLT/min, top pick)
- surveys_runs.csv : resumo por rodada (quantidade, média/mín/máx de recompensa e RLT/min)
- click_featured.csv: bloco de click da /featured por rodada (Campaign ID, título, recompensa, duração)
- clicks_page.csv  : Turnstile presente/modo e "No Ads" por rodada
- bonus.csv        : progresso do bônus por rodada
- defenses.csv     : camadas de defesa vistas por página e rodada
- notifications.csv: notificações de crédito (sem repetição)
- history.csv      : linhas das tabelas de /history (sem repetição)
- submissions.csv  : linhas das tabelas de /tasks/submissions (sem repetição)
"""
import csv
import glob
import json
import os
import sys
from statistics import mean

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import ARTIFACTS_DIR

RUNS_DIR = os.path.join(ARTIFACTS_DIR, "collect", "runs")
CSV_DIR = os.path.join(ARTIFACTS_DIR, "collect", "csv")


def write(name, header, rows):
    path = os.path.join(CSV_DIR, name)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} linhas")


def table_rows(snap, page, seen):
    out = []
    for t in snap["pages"].get(page, {}).get("tables", []):
        for r in t["rows"]:
            key = tuple(r)
            if r and key not in seen:
                seen.add(key)
                out.append([snap["collected_at"], " | ".join(t["headers"])] + r)
    return out


def run():
    files = sorted(glob.glob(os.path.join(RUNS_DIR, "*.json")))
    if not files:
        raise SystemExit("[ERRO] Nenhum snapshot em artifacts/collect/runs/. Rode tests/collect_timewall.py.")
    os.makedirs(CSV_DIR, exist_ok=True)

    surveys, runs, click, clicks, bonus, defenses, notes, history, subs = ([] for _ in range(9))
    seen_notes, seen_hist, seen_subs = set(), set(), set()
    for path in files:
        with open(path, encoding="utf-8") as f:
            snap = json.load(f)
        ts, pages = snap["collected_at"], snap["pages"]

        cards = pages.get("/surveys", {}).get("cards", [])
        for c in cards:
            surveys.append([ts, c["position"], c["task_id"], c["type"], c["reward_rlt"], c["minutes"],
                            c["rlt_per_min"], c["top_pick"], c["best_badge"], c["provider"]])
        rewards = [c["reward_rlt"] for c in cards if c["reward_rlt"]]
        rpm = [c["rlt_per_min"] for c in cards if c["rlt_per_min"]]
        runs.append([ts, len(cards),
                     round(mean(rewards), 4) if rewards else None, min(rewards, default=None),
                     max(rewards, default=None), round(mean(rpm), 4) if rpm else None,
                     max(rpm, default=None)])

        fc = (pages.get("/featured") or {}).get("click") or {}
        click.append([ts, fc.get("campaign_id"), fc.get("title"), fc.get("reward"),
                      fc.get("duration_sec"), fc.get("unavailable_visible")])

        cp = pages.get("/clicks", {})
        modes = ",".join(w["mode"] for w in cp.get("turnstile_widgets", []))
        clicks.append([ts, cp.get("turnstile_present"), modes, cp.get("no_ads_visible")])

        b = pages.get("/bonus-clicks", {})
        bonus.append([ts, b.get("earned"), b.get("required"), b.get("progress_pct"), b.get("every_hours"),
                      b.get("bonus_rate_pct"), b.get("min_bonus_rlt"), b.get("max_bonus_rlt")])

        for page, data in pages.items():
            defenses.append([ts, page, ",".join(data.get("defenses", []))])

        for n in (pages.get("/featured") or {}).get("notifications", []):
            if n not in seen_notes:
                seen_notes.add(n)
                notes.append([ts, n])

        history += table_rows(snap, "/history", seen_hist)
        subs += table_rows(snap, "/tasks/submissions", seen_subs)

    print(f"[INFO] {len(files)} rodada(s) consolidada(s) em {CSV_DIR}")
    write("surveys.csv", ["coletado_em", "posicao", "task_id", "tipo", "recompensa_rlt", "minutos",
                          "rlt_por_min", "top_pick", "best_badge", "provedor"], surveys)
    write("surveys_runs.csv", ["coletado_em", "qtd", "recompensa_media", "recompensa_min",
                               "recompensa_max", "rlt_por_min_medio", "rlt_por_min_max"], runs)
    write("click_featured.csv", ["coletado_em", "campaign_id", "titulo", "recompensa", "duracao_s",
                                 "sem_anuncios"], click)
    write("clicks_page.csv", ["coletado_em", "turnstile", "modo", "no_ads_visivel"], clicks)
    write("bonus.csv", ["coletado_em", "ganho_7d", "necessario", "progresso_pct", "a_cada_h",
                       "taxa_bonus_pct", "bonus_min_rlt", "bonus_max_rlt"], bonus)
    write("defenses.csv", ["coletado_em", "pagina", "camadas"], defenses)
    write("notifications.csv", ["primeira_vez_em", "texto"], notes)
    write("history.csv", ["primeira_vez_em", "colunas"], history)
    write("submissions.csv", ["primeira_vez_em", "colunas"], subs)


if __name__ == "__main__":
    run()
