
from pathlib import Path
import pandas as pd
import re

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "un"
OUTPUT = ROOT / "data" / "processed" / "tabular" / "un"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Configuración verificada a partir de los títulos
# originales de los archivos.
FILES = {
    "Download-GDPconstant-NCU-countries.xlsx": {
        "unit": "national currency",
        "price_basis": "constant",
        "base_year": 2020,
        "indicator": None,
    },
    "Download-GDPcurrent-NCU-countries.xlsx": {
        "unit": "national currency",
        "price_basis": "current",
        "base_year": None,
        "indicator": None,
    },
    "Download-GDPcurrent-USD-all.xlsx": {
        "unit": "current USD",
        "price_basis": "current",
        "base_year": None,
        "indicator": None,
    },
    "Download-GDPgrowth-USD-all.xlsx": {
        "unit": "annual percent change",
        "price_basis": "growth of constant-price series",
        "base_year": 2020,
        "indicator": None,
    },
    "Download-GDPPC-USD-all.xlsx": {
        "unit": "current USD per person",
        "price_basis": "current",
        "base_year": None,
        "indicator": "Gross Domestic Product (GDP) per capita",
    },
    "Download-GDPPCconstant-USD-all.xlsx": {
        "unit": "constant 2020 USD per person",
        "price_basis": "constant",
        "base_year": 2020,
        "indicator": "Gross Domestic Product (GDP) per capita",
    },
    "Download-GDPPCgrowth-USD-all.xlsx": {
        "unit": "annual percent change",
        "price_basis": "growth of constant-price series",
        "base_year": 2020,
        "indicator": "Gross Domestic Product (GDP) per capita",
    },
}

all_frames = []

for filename, config in FILES.items():

    file = RAW / filename

    if not file.exists():
        raise FileNotFoundError(file)

    print(f"\nPROCESANDO: {filename}")

    df = pd.read_excel(
        file,
        sheet_name=0,
        header=2,
        dtype=object
    )

    # Adaptar los diferentes nombres de columnas
    df = df.rename(columns={
        "Area/CountryID": "country_id",
        "CountryID": "country_id",
        "Area/Country": "country",
        "Country": "country",
        "Currency": "currency",
        "IndicatorName": "indicator"
    })

    # Los archivos de PIB per capita no traen
    # columna IndicatorName.
    if "indicator" not in df.columns:
        if config["indicator"] is None:
            raise ValueError(
                f"Falta IndicatorName en {filename}"
            )
        df["indicator"] = config["indicator"]

    # Conservar la moneda original cuando existe
    if "currency" not in df.columns:
        df["currency"] = pd.NA

    required = [
        "country_id",
        "country",
        "indicator",
        "currency"
    ]

    missing = [
        col for col in required
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Columnas ausentes en {filename}: {missing}"
        )

    # Detectar años sin asumir un intervalo fijo
    year_columns = [
        col for col in df.columns
        if re.fullmatch(r"\d{4}", str(col))
    ]

    if not year_columns:
        raise ValueError(
            f"No se encontraron años en {filename}"
        )

    # Transformar columnas anuales en filas
    long_df = df.melt(
        id_vars=required,
        value_vars=year_columns,
        var_name="year",
        value_name="value_original"
    )

    long_df["year"] = long_df["year"].astype(int)

    long_df["value"] = pd.to_numeric(
        long_df["value_original"],
        errors="coerce"
    )

    # Solo conservar observaciones numéricas
    long_df = long_df.dropna(
        subset=["value"]
    ).copy()

    # Metadatos de procedencia
    long_df["unit"] = config["unit"]
    long_df["price_basis"] = config["price_basis"]

    # Para las tasas, este año identifica
    # la base de precios de la serie subyacente.
    long_df["base_year"] = config["base_year"]

    long_df["source"] = "United Nations"
    long_df["dataset"] = "National Accounts"
    long_df["original_file"] = filename

    columns = [
        "country_id",
        "country",
        "currency",
        "indicator",
        "year",
        "value",
        "unit",
        "price_basis",
        "base_year",
        "source",
        "dataset",
        "original_file"
    ]

    long_df = long_df[columns]

    # Comprobar posibles duplicados
    duplicates = long_df.duplicated(
        subset=[
            "country_id",
            "indicator",
            "year"
        ]
    ).sum()

    if duplicates:
        raise ValueError(
            f"{filename}: {duplicates} duplicados"
        )

    # Guardar cada conjunto por separado
    output = OUTPUT / (
        file.stem.replace("Download-", "")
        .lower() + "_normalized.csv"
    )

    long_df.to_csv(
        output,
        index=False,
        encoding="utf-8"
    )

    print("Observaciones:", len(long_df))
    print("Paises/regiones:", long_df["country_id"].nunique())
    print("Indicadores:", long_df["indicator"].nunique())
    print(
        "Periodo:",
        long_df["year"].min(),
        "-",
        long_df["year"].max()
    )
    print("Unidad:", config["unit"])
    print("Guardado:", output.name)

    all_frames.append(long_df)

# Crear también un CSV conjunto para las
# siete fuentes, conservando original_file.
combined = pd.concat(
    all_frames,
    ignore_index=True
)

combined_file = OUTPUT / "un_other_datasets.csv"

combined.to_csv(
    combined_file,
    index=False,
    encoding="utf-8"
)

print("\nNORMALIZACION ONU COMPLETADA")
print("=" * 60)

print("Archivos procesados:", len(FILES))
print("Observaciones totales:", len(combined))
print("Paises/regiones:", combined["country_id"].nunique())
print("Indicadores distintos:", combined["indicator"].nunique())

print("\nARCHIVOS Y OBSERVACIONES:")
print(
    combined.groupby("original_file")
    .size()
    .to_string()
)

print("\nArchivo combinado:", combined_file)
