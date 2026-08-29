import io
import csv
import requests
import polars as pl


def bulk_geocode_census(
    addresses: list[str],
    batch_size: int = 10_000,
) -> dict[int, tuple[float | None, float | None]]:
  
    results = {}

    for batch_start in range(0, len(addresses), batch_size):
        batch_end = min(batch_start + batch_size, len(addresses))
        batch = addresses[batch_start:batch_end]

        print(f"  Batch {batch_start // batch_size + 1}: "
              f"records {batch_start}–{batch_end}…")

        csv_content = _build_request_csv(batch, batch_start)
        response = _post_to_census(csv_content)

        if response is None:
            continue

        _parse_response(response.text, results)

    return results


def merge_coords_into_df(
    df: pl.DataFrame,
    coords_map: dict[int, tuple[float | None, float | None]],
    lat_col: str,
    lon_col: str,
) -> pl.DataFrame:
    lats = []
    lons = []
    for i in range(df.shape[0]):
        lat, lon = coords_map.get(i, (None, None))
        lats.append(lat)
        lons.append(lon)

    return df.with_columns([
        pl.Series(lat_col, lats),
        pl.Series(lon_col, lons),
    ])

def _build_request_csv(batch: list[str], offset: int) -> str:
    """Build the CSV payload for the Census bulk endpoint (no header row)."""
    lines = []
    for i, addr in enumerate(batch):
        idx = offset + i
        clean = addr.replace(",", " ").replace("\n", " ").strip()
        lines.append(f"{idx},{clean},,,")
    return "\n".join(lines)


def _post_to_census(csv_content: str) -> requests.Response | None:
    response = requests.post(
        "https://geocoding.geo.census.gov/geocoder/locations/addressbatch",
        files={"addressFile": ("addresses.csv", csv_content, "text/csv")},
        data={"benchmark": "Public_AR_Current", "format": "csv"},
        timeout=120,
    )

    if response.status_code != 200:
        print(f"  ⚠ Batch failed: HTTP {response.status_code}")
        print(f"    {response.text[:200]}")
        return None

    return response


def _parse_response(text: str, results: dict) -> None:
    reader = csv.reader(io.StringIO(text))
    for row in reader:
        if len(row) < 6:
            continue

        idx = int(row[0])
        match_status = row[2].strip()

        if match_status == "Match" and row[5].strip():
            lon_str, lat_str = row[5].strip().split(",")
            results[idx] = (float(lat_str), float(lon_str))
        else:
            results[idx] = (None, None)


# Main pipeline


def geocode_dataframe(df: pl.DataFrame) -> pl.DataFrame:
    n = df.shape[0]
# --- Vacant address ---
    print(f"Geocoding {n} vacant addresses via Census Bulk API…")
    vacant_addresses = df.select(pl.concat_str(
            pl.col("FULLADDR"),
            pl.lit("Baltimore MD"),
            pl.col("ZIP_CODE"),
            separator=" ",
        )
    ).to_series().to_list()
    vacant_coords = bulk_geocode_census(vacant_addresses)
    df = merge_coords_into_df(df, vacant_coords, "vacant_lat", "vacant_lon")

    vacant_ok = sum(1 for v in df["vacant_lat"].to_list() if v is not None)
    print(f"✓ Vacant: {vacant_ok}/{n} geocoded\n")

# --- Owner mailing addresses ---
    print(f"Geocoding {n} owner addresses via Census Bulk API…")
    owner_addresses = df["MAILTOADD"].to_list()
    owner_coords = bulk_geocode_census(owner_addresses)
    df = merge_coords_into_df(df, owner_coords, "owner_lat", "owner_lon")

    owner_ok = sum(1 for v in df["owner_lat"].to_list() if v is not None)
    print(f"✓ Owners: {owner_ok}/{n} geocoded")

    return df