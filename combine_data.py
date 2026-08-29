import marimo

__generated_with = "0.24.0"
app = marimo.App(width="medium")


@app.cell
def _(mo):
    mo.md(r"""
    Here we're gonna combine the vacant houses data set with real property so we don't have to do it on deploy.

    Too much memory!
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ### Step 1: read the CSV data
    """)
    return


@app.cell
def _():
    import marimo as mo
    import polars as pl

    data_path = mo.notebook_location() / "data"

    vacant_building_notices_df = pl.read_csv(str(data_path / "vacant_building_notices.csv"))
    real_property_data_df = pl.read_csv(
        str(data_path / "real_property_data.csv"),
        infer_schema_length=10000
    )
    vacant_houses_with_owners_df = vacant_building_notices_df.join(
        real_property_data_df,
        on="BLOCKLOT",
        how="left"
    )
    vacant_houses_with_owners_df.write_csv(str(data_path / "vacant_houses_with_owners.csv"))
    vacant_houses_with_owners_df.head(50).write_csv(str(data_path / "vacant_houses_with_owners_sample.csv"))
    return mo, pl, vacant_houses_with_owners_df


@app.cell
def _(mo):
    mo.md(r"""
    ### Step 2: Get a count of vacants
    """)
    return


@app.cell
def _(mo, vacant_houses_with_owners_df):
    blklotcount = mo.sql(
        f"""
        select
        v."BLOCKLOT",
        count(v."BLOCKLOT") as real_property_count
        from vacant_houses_with_owners_df as v
        group by v."BLOCKLOT"
        order by real_property_count desc
        """,
        output=False
    )
    return (blklotcount,)


@app.cell
def _(mo):
    mo.md(r"""
    ### Step 3: Filter list to owners w/ Baltimore mailing addresses
    """)
    return


@app.cell
def _(mo, vacant_houses_with_owners_df):
    bmore_vacant_owners = mo.sql(
        f"""
        select 
            v."NoticeNum",
            v."MAILTOADD",
            substr(v."MAILTOADD", -5) as mailingZip,
            regexp_matches(v."MAILTOADD", 'P.*\\s*O.*\\s*BOX') as poBox
        from vacant_houses_with_owners_df as v
        where
            poBox = false
            and mailingZip in (
            '21201',
            '21202',
            '21203',
            '21204',
            '21205',
            '21206',
            '21207',
            '21208',
            '21209',
            '21210',
            '21211',
            '21212',
            '21213',
            '21214',
            '21215',
            '21216',
            '21217',
            '21218',
            '21219',
            '21220',
            '21221',
            '21222',
            '21223',
            '21224',
            '21225',
            '21226',
            '21227',
            '21228',
            '21229',
            '21230',
            '21231',
            '21233',
            '21234',
            '21235',
            '21236',
            '21237',
            '21239',
            '21240',
            '21241',
            '21244',
            '21250',
            '21251',
            '21252',
            '21263',
            '21264',
            '21270',
            '21273',
            '21275',
            '21278',
            '21279',
            '21281',
            '21282',
            '21284',
            '21285',
            '21286',
            '21287',
            '21289',
            '21290',
            '21297',
            '21298'
            )
        """,
        output=False
    )
    return (bmore_vacant_owners,)


@app.cell
def _(mo):
    mo.md(r"""
    ### Step 4: Write summary stats to Parquet file
    """)
    return


@app.cell
def _(blklotcount, bmore_vacant_owners, pl, vacant_houses_with_owners_df):
    total_vacant_owners_count = vacant_houses_with_owners_df.shape[0]
    bmore_vacant_owners_count = bmore_vacant_owners.shape[0]
    non_bmore_vacant_owners_count = total_vacant_owners_count - bmore_vacant_owners_count
    local_ownership_rate = round((bmore_vacant_owners_count / total_vacant_owners_count) * 100, 2)

    summary_stats = pl.DataFrame([{
        "total_bmore_vacants": len(blklotcount),
        "bmore_vacant_owners": bmore_vacant_owners_count,
        "non_bmore_vacant_owners": non_bmore_vacant_owners_count,
        "local_ownership_rate": local_ownership_rate
    }])
    summary_stats.write_parquet("public/summary_stats.parquet")
    return


if __name__ == "__main__":
    app.run()
