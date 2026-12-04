
from pathlib import Path
import pandas as pd
import re

ROOT = Path(__file__).resolve().parents[2]
IMF = ROOT / "data" / "raw" / "imf"

file = next(IMF.glob("dataset_*IMF.RES_WEO*.csv"))

df = pd.read_csv(
    file,
    dtype=str,
    low_memory=False
)

# Quitar el prefijo del país y el sufijo de frecuencia
# Ejemplo: SYR.NGDP_RPCH.A -> NGDP_RPCH
df["indicator_code"] = df["SERIES_CODE"].str.extract(
    r"^[^.]+\.(.+)\.[^.]+$"
)

# Identificar indicadores sin duplicarlos por país
indicators = (
    df[["indicator_code", "INDICATOR", "UNIT", "SCALE"]]
    .drop_duplicates()
    .sort_values("indicator_code")
)

print("\nINDICADORES ECONOMICOS DEL FMI")
print("=" * 60)

print("Series totales:", len(df))
print("Codigos de indicadores distintos:",
      df["indicator_code"].nunique())

print("\nINDICADORES:")
print(
    indicators.to_string(
        index=False,
        max_rows=100
    )
)

# Revisar la información temporal
print("\nINFORMACION SOBRE PROYECCIONES")
print("=" * 60)

columns = [
    "PUBLICATION_DATE",
    "LATEST_ACTUAL_ANNUAL_DATA",
    "BASIS_OF_PROJECTIONS"
]

for col in columns:
    if col in df.columns:
        print(f"\n{col}")
        print(
            df[col]
            .value_counts(dropna=False)
            .head(12)
            .to_string()
        )

# Comprobar años disponibles
year_cols = [
    col for col in df.columns
    if re.fullmatch(r"\d{4}", col)
]

print("\nPeriodo:", min(year_cols), "-", max(year_cols))
