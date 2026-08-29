import marimo

__generated_with = "0.24.0"
app = marimo.App()


@app.cell
def _(pl):
    from census_geocode_api_call import geocode_dataframe

    # read in all records with complete address records
    vacant_houses_with_owners = pl.read_csv("data/vacant_houses_with_owners.csv", truncate_ragged_lines=True).drop_nulls(subset=["FULLADDR", "MAILTOADD"])
    print(f"Loaded {vacant_houses_with_owners.shape[0]} records")

    # geocode the data with the Census API
    vacant_houses_with_owners_and_coordinates = geocode_dataframe(vacant_houses_with_owners)

    # filter out any records that did return lat / long data
    vacant_houses_with_owners_and_coordinates_complete = vacant_houses_with_owners_and_coordinates.filter(
        pl.col("vacant_lat").is_not_null() &
        pl.col("vacant_lon").is_not_null() &
        pl.col("owner_lat").is_not_null() &
        pl.col("owner_lon").is_not_null()
    )
    print(f"Records with complete coordinates: {vacant_houses_with_owners_and_coordinates_complete.shape[0]} / "
          f"{vacant_houses_with_owners_and_coordinates.shape[0]}")

    vacant_houses_with_owners_and_coordinates_complete.write_parquet("public/flow_map_data.parquet")
    return


@app.cell
def _():
    import urllib.request
    import json

    baltimore_zips = [
        '21201', '21202', '21203', '21204', '21205', '21206', '21207', '21208',
        '21209', '21210', '21211', '21212', '21213', '21214', '21215', '21216',
        '21217', '21218', '21219', '21220', '21221', '21222', '21223', '21224',
        '21225', '21226', '21227', '21228', '21229', '21230', '21231', '21233',
        '21234', '21235', '21236', '21237', '21239', '21240', '21241', '21244',
        '21250', '21251', '21252', '21263', '21264', '21270', '21273', '21275',
        '21278', '21279', '21281', '21282', '21284', '21285', '21286', '21287',
        '21289', '21290', '21297', '21298'
    ]

    # Download existing GeoJSON from OpenDataDE
    url = "https://raw.githubusercontent.com/OpenDataDE/State-zip-code-GeoJSON/master/md_maryland_zip_codes_geo.min.json"
    output_file = "maryland_zip_codes.geojson"

    print("Downloading Maryland ZIP code boundaries...")
    urllib.request.urlretrieve(url, output_file)

    # Verify it loaded
    with open(output_file) as f:
        data = json.load(f)
        print(f"Loaded {len(data['features'])} ZIP code features")
        print(f"Saved to {output_file}")
    return (baltimore_zips,)


@app.cell
def _(baltimore_zips, mo):
    import geopandas as gpd
    import plotly.graph_objects as go
    import polars as pl

    vacant_houses_with_coordinates = pl.read_parquet("public/flow_map_data.parquet")

    # Filter to Baltimore owner addresses
    vacants_with_bmore_owners = vacant_houses_with_coordinates.filter(
        (pl.col("MAILTOADD").str.slice(-5).is_in(baltimore_zips))
        & (~pl.col("MAILTOADD").str.contains(r'P.*\s*O.*\s*BOX'))
    )

    # Extract zip from MAILTOADD and count by zip
    df_with_owner_zip = vacants_with_bmore_owners.with_columns(
        pl.col("MAILTOADD").str.slice(-5).alias("owner_zip")
    )

    zip_counts = (
        df_with_owner_zip
        .group_by("owner_zip")
        .len()
        .rename({"len": "vacant_count"})
    )

    # Load the zip code boundaries
    full_geojson = gpd.read_file("maryland_zip_codes.geojson")

    # Filter the rows for Baltimore zip code
    geojson_data = full_geojson[full_geojson["ZCTA5CE10"].astype(str).isin([str(z) for z in baltimore_zips])]

    # Build choropleth map
    fig = go.Figure(go.Choroplethmap(
        geojson=geojson_data.__geo_interface__,
        locations=zip_counts["owner_zip"].to_list(),
        z=zip_counts["vacant_count"].to_list(),
        featureidkey="properties.ZCTA5CE10",
        colorscale="Hot",
        colorbar=dict(title="Vacant Homes"),
        marker_line_width=0.5,
        marker_opacity=0.7,
    ))

    fig.update_layout(
        title=f"Vacant Homes by Zip Code (Baltimore Owners) — {vacants_with_bmore_owners.shape[0]} properties",
        map=dict(
            style="carto-darkmatter",
            center=dict(lat=39.2904, lon=-76.6122),
            zoom=10,
        ),
        margin=dict(t=50, b=0, l=0, r=0),
        height=600,
    )

    mo.ui.plotly(fig)
    return (pl,)


@app.cell
def _():
    import marimo as mo

    return (mo,)


if __name__ == "__main__":
    app.run()
