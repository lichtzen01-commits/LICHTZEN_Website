# UV Lamp Finder data

The page is `/en/lamp-finder/`. It searches `deploy/site/assets/lamp-finder.json`, which `scripts/lamp_finder.py build` writes on every build.

## What goes public

- LICHTZEN catalogue models from our own product pages: model code, lamp family and the family range only. The per-model dimension columns on the mercury, metal halide and gallium pages are not used until engineering checks them.
- Lamp DB rows whose public column (`공개`, `공개여부`, `검토상태`) is `Y`, `공개` or `승인`. Only their reviewed fields go out.
- The source list in `sources_appendix.json` (55 links of the brief: 34 dealers, 6 marketplaces, 15 technical documents). A listed source is a starting point for research. It does not mean its catalogue was collected.

The sheet `당사 제작·시험` (customers, orders, test notes) is never exported.

## Import the two workbooks

The workbooks stay outside this repository. Run the import on a computer that has them:

```bash
python3 scripts/lamp_finder.py import Lichtzen_UV_Lamp_DB_20.xlsx UV_Curing_Lamp_Suppliers_by_Country.xlsx --dry-run
```

The dry run prints which columns were recognised, how many rows are public, and a review list (rows without a source, relations to lamps that are not public, values that changed since the last import). Then run it without `--dry-run`. It writes `imported_public.json`, which holds approved rows only, and the next build adds them to the search.

Running the import twice gives the same file. Codes are read as text, so leading zeros and suffixes are kept. A formula cell with no saved value stays "unknown", never 0. W/cm is calculated only from a rated W and a stated arc length.

## Tests

```bash
node scripts/test_lamp_finder.js
```
