# Faceted Browser

Faceted browser for paintings from the [The Metropolitan Museum of Art's Open Access collection](https://www.metmuseum.org/hubs/open-access).  Explore creating new (hierarchical) facets for this collection and feel free to use this as a starting point for your final projects.



## Running it

1. Open `index.html` in a browser.
2. For **TSV**, choose `browser.tsv`.
3. For **Images**, choose the `images` folder.
4. For **Hierarchy** (optional), choose `tags_hierarchy.tsv`.

## File formats

### `browser.tsv`

One row per image. Columns:

- `image` (required, first column) — filename of the image in `images/`.
- `title` (optional) — label shown on each card. Not a facet.
- `facet: Name` — any column headed this way becomes a filterable facet
  in the sidebar, labeled `Name`. Right now that's `facet: Department`
  and `facet: Tags`. Columns without the `facet:` prefix (like `Artist
  Display Name` and `Medium`) are ignored.
- Use `|` to give a cell multiple values, e.g. `Men|Boats`.

### `tags_hierarchy.tsv`

Optional. Groups otherwise-flat facet values under parent categories
without editing `browser.tsv`. One grouping per line:

    Tags: Animals > Birds > Doves
    Tags: Animals > Ox

Each line names a facet (matching its `facet: Name` label) and a path
ending in a value that already appears in the data. Intermediate levels
are implied automatically — the line above is enough to also nest
`Birds` under `Animals`, even though `Birds` never appears on its own
line.

## Try it yourself

1. Look through the images in `images/` and invent your own facet —
   some way of categorizing the paintings that isn't already captured. Add a new `facet: Name` column to
   `browser.tsv` and fill in a value for each row.
2. If any of the values of that facet (or any existing facets) naturally group into categories, add
   the groupings to `tags_hierarchy.tsv` (e.g.
   `Medium: Print > Woodcut`).
3. Reload `index.html` and reselect all three files to see the new
   facet in the sidebar.
# predictive-instruments
