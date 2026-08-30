# Following a supplied PowerPoint template

Use this route when the user provides a PPTX/POTX reference, brand template or a
finished deck whose visual system must be continued.

## Authority order

1. User instructions and approved brand rules.
2. Supplied master/layout/placeholder geometry and approved assets.
3. `assets/theme.json` semantic roles and visual-contract QA.
4. Default consulting-deck styling.

The reference template wins on brand identity; the visual contract still wins on
source discipline, page-module boundaries, component metadata and final QA.

## Preflight inventory

Before generating pages, record:

- slide size and orientation;
- master and layout names;
- title, body, footer and page-number placeholders;
- theme fonts and fallback fonts;
- theme colors and any approved extended palette;
- logo, confidentiality and legal elements;
- recurring grids, margins and vertical baselines;
- chart, table, card and divider patterns;
- examples of cover, core analysis, recommendation and appendix pages.

Do not infer a reusable rule from a one-off decorative slide. Prefer repeated
patterns across three or more pages.

## Token mapping

Map template attributes to semantic roles instead of copying local formatting:

| Semantic role | Template source |
|---|---|
| `primary` | Main brand/navigation color |
| `accent` | Threshold, exception or approved highlight |
| `text` / `secondary_text` | Body and supporting copy styles |
| `line` / `fill` | Table rules and neutral surfaces |
| `action_title` | Core analytical page title placeholder |
| `body`, `table_body`, `chart_label` | Repeated body/chart/table styles |
| grid and footer | Dominant core-page geometry |

If the template exposes more colors or sizes than the visual contract allows,
retain only roles that have a repeatable business meaning. Record approved
exceptions in the project theme override; never hide them in a page module.

## Generation rules

1. Start from the supplied presentation so masters, layouts and relationships are
   preserved.
2. Select the nearest approved layout for each page brief.
3. Use placeholders when they exist; do not cover them with duplicate text boxes.
4. Preserve logo aspect ratio and exclusion zone.
5. Keep template-owned footer/legal elements unchanged unless the user requests a
   modification.
6. Use `PageCanvas` regions adapted from the selected template geometry.
7. Tag generated analytical components even when their styling comes from the
   template.
8. Do not copy client data or assets from a reference deck into the public skill
   repository.

## QA

In addition to normal v2 QA, compare a rendered montage against the reference for:

- title baseline and line wrapping;
- left/right content boundaries;
- footer and page-number placement;
- logo position and scale;
- table header/row treatment;
- chart label, gridline and legend treatment;
- whitespace and content density by page type;
- font substitution on the target renderer.

Open at least one cover, one analytical page, one table page and one appendix page
in desktop PowerPoint before delivery. A LibreOffice render does not prove that
all master, SVG or embedded-font behavior is identical in Office.
