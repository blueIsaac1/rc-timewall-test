"""
Resumo offline das camadas de defesa vistas nas rodadas (lê os *_mapping.json já gravados).

Não abre navegador e não acessa a rede: reclassifica a rede registrada de cada
mapeamento com tests/helpers/timewall.classify_defenses e imprime/grava o resumo
em artifacts/screenshots/defenses_summary.json.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import SCREENSHOTS_DIR
from tests.helpers.timewall import DEFENSE_LAYERS, classify_defenses

OUTPUT_JSON = os.path.join(SCREENSHOTS_DIR, "defenses_summary.json")


def run():
    files = sorted(glob.glob(os.path.join(SCREENSHOTS_DIR, "*_mapping.json")))
    if not files:
        raise SystemExit("[ERRO] Nenhum *_mapping.json em artifacts/screenshots/. Rode as Fases 5/6 antes.")

    per_page = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        name = os.path.basename(path).replace("_mapping.json", "")
        per_page[name] = classify_defenses(data.get("network", []))

    print(f"{'camada':<20}" + "".join(f"{n[:16]:>18}" for n in per_page))
    for layer, desc, _ in DEFENSE_LAYERS:
        row = "".join(f"{len(per_page[n].get(layer, {}).get('requisicoes', [])):>18}" for n in per_page)
        print(f"{layer:<20}{row}   # {desc}")

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(per_page, f, ensure_ascii=False, indent=2)
    print(f"\n[INFO] Resumo salvo em: {OUTPUT_JSON}")


if __name__ == "__main__":
    run()
