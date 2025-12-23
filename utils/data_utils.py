import pandas as pd

# Load events data from CSV
def load_events(path: str = "data/events.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    return df

# Load housing prices from CSV
def load_housing_prices(path: str = "data/housing_prices.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["region", "date"]).reset_index(drop=True)
    return df