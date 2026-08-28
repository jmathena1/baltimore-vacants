import marimo

__generated_with = "0.14.6"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""# Who owns the vacant homes in Baltimore?""")
    return


@app.cell(hide_code=True)
def _(mo, total_bmore_vacants):
    mo.md(f"""
    There are about {total_bmore_vacants:,} vacant homes in Baltimore City, according to the Mayor's office. 

    City, state, and federal entities own about 1,000 of those houses. 

    So who owns the rest? 
    """).callout(kind='neutral')
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
    ## Data Collection and Wrangling
    Thanks to Open Baltimore data, we can filter the [Vacant Building Notices](https://data.baltimorecity.gov/datasets/691d65a5f85640e6aaa46930bd9dc102_1/explore?location=39.296383%2C-76.620458%2C11.51&showTable=true) (VBNs) dataset with the city's [Real Property Information](https://data.baltimorecity.gov/datasets/baltimore::real-property-information-2/explore?location=39.294088%2C-76.628072%2C14.18&showTable=true) to gather mailing addresses on file for all vacant homes.


    I downloaded the VBNs and Real Property data as CSVs to make my life easier, and because those datasets aren't updated that often. I downloaded them both on 6/27/2025. 

    The real property data is very wide (~200 columns, I think?), so I only kept the mailing address and block lot columns; the block lot is shared between datasets and allows me to connect a vacant home to an owner (or at least a mailbox where someone can reach the owner).

    I read the two CSVs into Polars Dataframes and joined them on the `BLOCKLOT` column. I did that in another notebook stored in the same GitHub repository as this one.

    I noticed that there were more records on my resulting dataset after the join. So I ran a query to count how many times each block lot appeared in the combined dataset with vacant houses and addresses. I counted 7 block lots that appear more than once in the real property records. My guess is that these properties have apartments, are mixed use, or have ADUs on the block lot.
    """
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        rf"""
    ## Analysis

    I grabbed Baltimore area zip codes from [Zip Codes.com](https://www.zip-codes.com/city/md-baltimore.asp). Now this will technically pull some county addresses, but I'm just trying to see who may own these vacants and is still in the area so I'm good with that for now.

    Next, I extracted the zip code from the mailing address listed for each vacant home by pulling the last five values in each address string. I eyeballed the data and it looked the last five values was always the zip code.

    Finally, I checked if the mailing address zip code lived in our Baltimore area zip code list and attempted to filter out PO Boxes with a regular expression.
    """
    )
    return


@app.cell(hide_code=True)
def _(bmore_vacant_owners, local_ownership_rate, mo):
    mo.md(f"""
    **So by my count, {bmore_vacant_owners:,} vacant houses in Baltimore are owned by an entity with a mailing address nearby.**

    **That's {local_ownership_rate}% of vacant houses citywide.**
    """).callout(kind='info')
    return


@app.cell
def _(bmore_vacant_owners, mo, non_bmore_vacant_owners):
    import plotly.graph_objects as go

    labels = ['Baltimore Owners', 'Non-Baltimore Owners']
    values = [bmore_vacant_owners, non_bmore_vacant_owners]
    custom_colors = ['#241773', '#DF4601']

    # gets around Pandas requirement when using plotly.express
    fig = go.Figure(data=[go.Pie(
        labels=labels, 
        values=values,
        textinfo='percent+label', # Adds the percentages and labels to the slices
        marker=dict(colors=custom_colors) 
    )])

    fig.update_traces(textinfo='percent+label')
    fig.update_layout(margin=dict(t=50, b=0, l=0, r=0), showlegend=False)

    mo.ui.plotly(fig)

    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
    ## Discussion

    ### That's a lot of locals!
    I mean don't get me wrong, Baltimore has struggled with population loss and vacant housing for most of my life and it is not great that more than a third of the vacant houses aren't even owned by people who live 'round here.

    But, it's almost worse that most the people sitting on thoses houses *are* from 'round here! Can y'all help us out??

    ### How accurate are these mailing addresses?
    I do not know how the city adds these addresses to the real property records. It is possible that out of town developers are using someone local to hide the fact that they are doing nothing with houses that could use some love. 

    I know for a fact that when homeowners die, it can take the city and state a *very* long to update the owner and point of contact for a property if it is no longer owner occupied. 

    But, vacants may have a more stringent process and I did try to eliminate PO Boxes.
    """
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
    ## Futher reading on vacant homes in Baltimore
    - [Addressing Baltimore's Vacant Properties at Scale](https://storymaps.arcgis.com/stories/19ae8270476740408f3ec603a3c6e92d)
    - [Baltimore City's Vacant Housing Dashboard](https://app.powerbigov.us/view?r=eyJrIjoiOThlNTVkNGEtMWYyOC00Y2FlLTg0ODEtMDRhODEzNTFjMWJmIiwidCI6IjMxMmNiMTI2LWM2YWUtNGZjMi04MDBkLTMxOGU2NzljZTZjNyJ9&pageName=ReportSection)
    - [Whole Blocks, Whole City: Reclaiming Vacant Property Throughout Baltimore](https://rebuildmetro.com/wp-content/uploads/2024/05/ReBUILD-Metro_Whole-Blocks-Whole-City-sml.pdf)
    """
    )
    return


@app.cell
def _():
    import marimo as mo
    import polars as pl

    data_path = mo.notebook_location() / "public"
    summary_stats = pl.read_parquet(
        str(data_path / "summary_stats.parquet")
    )

    total_bmore_vacants = summary_stats["total_bmore_vacants"].item()
    bmore_vacant_owners = summary_stats["bmore_vacant_owners"].item()
    non_bmore_vacant_owners = summary_stats["non_bmore_vacant_owners"].item()
    local_ownership_rate = summary_stats["local_ownership_rate"].item()
    return (
        bmore_vacant_owners,
        local_ownership_rate,
        mo,
        non_bmore_vacant_owners,
        total_bmore_vacants,
    )


if __name__ == "__main__":
    app.run()
