"""Score the forecast models and save the result for the quarterly page in data/forecast_scores.csv."""
from pathlib import Path

from quarterly import compare_models, load_quarterly

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def build():
    train = load_quarterly(DATA_DIR / "amazon_quarterly.csv")["Total_Revenue"]
    actual = load_quarterly(DATA_DIR / "amazon_quarterly_holdout.csv")["Total_Revenue"]
    return compare_models(train, actual)[0].round(4)


if __name__ == "__main__":
    table = build()
    table.to_csv(DATA_DIR / "forecast_scores.csv", index=False)
    print(table)
