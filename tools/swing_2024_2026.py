"""After the V3 freeze: how much did the 2024-2026 results depend on the weekday? It chooses nothing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fivefold import v3  # noqa: E402
from fivefold.pipeline import save_json  # noqa: E402
from fivefold.robust import sweep  # noqa: E402

if __name__ == "__main__":
    configs = {name: config for name, config in v3.candidates().items() if name in ("V2", "S4")}
    table = sweep(configs, ["unseen"])
    table.to_csv(v3.FOLDER / "sweep_2024_2026.csv", index=False, lineterminator="\n")
    save_json(v3.summary(table), v3.FOLDER / "swing_2024_2026.json")
    print(table[table["left_out"].isna()][["name", "weekday", "total_return", "max_drawdown", "calmar", "trades"]].round(3).to_string(index=False))
