# Visual contract v2

This reference turns visual quality from taste guidance into a generation and
QA contract. Read it for every new deck that uses
`visual_contract_version: 2`.

## 1. Separate content density from delivery mode

Content density describes how much analytical evidence a page must carry.
Delivery mode describes how the audience will consume it. They are independent.

| Delivery mode | Audience behavior | Typography and layout consequence |
|---|---|---|
| `pre_read` | Reads without narration | Dense tables, compact annotations, 19pt action titles |
| `live_pitch` | Watches while a presenter speaks | Larger type, fewer objects, more pages, detail moved to appendix |
| `workshop` | Discusses and writes in-session | Larger prompts, navigation, explicit working space |

Set both at deck level:

```yaml
visual_contract_version: 2
content_density_target: research-heavy
delivery_mode: pre_read
visual_profile: analytical_blue
```

Apply the profile before constructing page canvases:

```python
from scripts.theme import DEFAULT_THEME, apply_visual_profile

theme = apply_visual_profile(DEFAULT_THEME, briefs["visual_profile"])
canvas = PageCanvas(slide, layout_id, delivery_mode=briefs["delivery_mode"], theme=theme)
```

Never reinterpret `research-heavy` as permission to use `pre_read` typography
for a live pitch. Split pages instead.

## 2. Theme is the single visual source of truth

Load `assets/theme.json` and `assets/visual_profiles.json` through
`scripts/theme.py`. Do not copy token values
into page modules.

Required token layers:

- semantic colors (`primary`, `accent`, `text`, `line`, `fill`, series roles);
- a type scale for each delivery mode;
- a 12-column grid and vertical baseline;
- component padding, gaps and border widths;
- chart series and benchmark roles;
- visual rule thresholds.

Page modules may request roles, never hex colors or ad-hoc point sizes. The
source linter and final PPTX QA enforce this rule.

### Color rules

1. Use no more than 12 explicit colors in a non-map deck.
2. One color role has one meaning across the deck.
3. Use `accent` for exceptions, thresholds and negative variance—not for
   decoration.
4. Use `positive` and `negative` only when the business meaning is truly
   directional.
5. Categorical maps may add the bounded `map.category_palette`; other pages may
   not borrow it.
6. Never create a near-duplicate tint inside a page module.

### Type rules

1. Use `text_role`, not a numeric size.
2. `set_font()` rejects sizes outside the selected delivery-mode scale.
3. A deck may use no more than 11 explicit sizes.
4. Never shrink a single object to make copy fit. Shorten, change the layout,
   split the page or move detail to appendix.
5. Charts, tables and footers use the same semantic scale as page text.

## 3. Plan the visual before generating shapes

Every page brief includes this mapping:

```yaml
visual:
  layout_id: chart_rail
  primary_exhibit_kind: native_chart
  focal_region: primary
```

The three fields answer different questions:

- `layout_id`: which registered spatial grammar applies;
- `primary_exhibit_kind`: which analytical object proves the title;
- `focal_region`: where that object must fit.

The action title is not the visual plan. A page whose title promises a trend but
whose body contains cards fails the contract.

## 4. Registered layout grammar

Use `LayoutEngine`; page modules must not reconstruct these layouts with local
coordinates.

| Layout ID | Primary use | Allowed primary exhibit kinds |
|---|---|---|
| `cover` | Minimal opening | `cover` |
| `full_exhibit` | One dominant proof | chart, table, benchmark, tree, waterfall, qualitative map |
| `chart_rail` | Chart plus interpretation rail | native chart, benchmark bar, waterfall |
| `table_focus` | Decision or evidence table | dense/option/scenario/RACI table |
| `comparison_split` | Explicit side-by-side comparison | chart, table, benchmark, comparison |
| `matrix_insights` | Matrix plus implications | 2x2, risk matrix, option table |
| `roadmap` | Quantified waves and gates | roadmap or dense table |
| `architecture` | Layered or relational system | architecture or driver tree |
| `hero_metric` | One dominant number with proof | chart, benchmark or hero metric |
| `decision_close` | Synthesis plus decision | table, decision summary or chart |
| `appendix_table` | Auditable backup | dense/source table |

Layout selection is semantic, not decorative. Do not rotate layouts merely to
create variety. At the same time, no core layout may repeat for more than two
consecutive pages; if it does, reconsider whether the analytical method is also
repeating.

## 5. Page modules use `PageCanvas`

The assembler creates a `PageCanvas` from the frozen brief and passes it to the
page module:

```python
def render(canvas, ctx):
    canvas.title(ctx.page_brief["action_title"])
    canvas.chart(
        "column",
        ctx.categories,
        [("Revenue", ctx.values)],
        region="primary",
    )
    canvas.text(
        ctx.page_brief["decision_implication"],
        region="insight",
        text_role="body",
    )
    canvas.footer(page_num=ctx.page_num, source=ctx.source)
```

Page modules must not:

- import `Cm`, `Pt` or `RGBColor`;
- call `slide.shapes.add_*`;
- contain six-digit hex strings;
- pass numeric font sizes;
- pass numeric coordinates to low-level layout helpers.

Run before assembly:

```bash
python scripts/qa_source.py <private-draft-dir>/pages --json
```

Raw coordinates remain legal only inside the approved layout/component
implementation files listed in `theme.json`.

## 6. Components carry machine-readable metadata

Every generated component tags its PowerPoint shape names:

```text
CD|kind=native_chart|role=primary|id=native_chart-01|layout=chart_rail
```

Metadata lets final-file QA verify:

- the promised primary exhibit exists;
- it is inside the declared focal region;
- the title and exhibit use the same layout ID;
- card budgets are respected;
- editable charts and tables are recognized as analytical objects.

Do not rename tagged shapes after generation unless the tag is rebuilt.

## 7. Cards are an exception, not the default grammar

A card represents a genuinely discrete object: an option, decision, KPI or
bounded recommendation. It is not a substitute for an exhibit.

Rules:

1. Use the single-shape `card()` component; never pair an empty rectangle with
   independently positioned text boxes.
2. Default maximum cards per core page: `pre_read=3`, `live_pitch=2`,
   `workshop=3`.
3. A card page still needs a primary analytical exhibit unless the brief names a
   card-compatible decision layout and the cards themselves contain the proof.
4. `card()` estimates text height before generation and raises when content does
   not fit.
5. If the page needs four or more parallel cards, use a table, matrix or split
   the page.

## 8. Prefer data-bound exhibits over pseudo-charts

A pseudo-chart is a collection of rectangles and labels whose geometry manually
encodes data. It is difficult to audit and usually drifts visually.

Use, in order:

1. native PowerPoint chart when the relationship is trend, comparison or
   composition;
2. `dense_table()` when exact values and definitions matter most;
3. semantic exhibit component such as `benchmark_bar()`, `driver_tree()` or
   `waterfall()` when the visual form has business meaning;
4. prose only when no structured relationship exists.

Do not hand-build bars, axes, legends or percentage rings in page modules. Every
data-bound exhibit must use registered evidence and return semantic manifest data
when the helper supports it.

## 9. Geometry and rhythm

1. All page-level regions derive from the 12-column grid.
2. Action titles occupy the full registered title region. They may not be
   shortened to leave an arbitrary right-side gap.
3. Primary components must stay inside their declared focal region, allowing a
   0.25cm tolerance for labels and line ends.
4. Footers use the registered footer baseline on every page.
5. Use at least `grid.min_component_gap_cm` between unrelated components.
6. Repeated geometric motifs must be generated algorithmically from a center,
   radius, step or grid—not positioned by eye.
7. The content region may contain intentional whitespace. Unexplained whitespace
   caused by undersized content or inconsistent bottom edges is a redesign
   signal, not a reason to add decoration.

## 10. Template-first route

If the user supplies a reference PPTX, follow `references/template-following.md`
before applying this default theme. The supplied template controls masters,
layouts, placeholders, logos and approved brand assets. The visual contract still
controls semantic type roles, grid alignment, exhibit metadata, page-module
boundaries and QA.

`scripts/create_template.py` produces a style gallery and seed deck. It is not a
replacement for a client-authored master template.

## 11. Required visual QA gates

For a v2 deck, all gates are mandatory:

```bash
python scripts/qa_briefs.py briefs.yaml --facts evidence.json --fail-on-warning --json
python scripts/qa_source.py pages --json
python scripts/qa_pptx.py deck.pptx --facts evidence.json --briefs briefs.yaml --json
python scripts/qa_render.py deck.pptx --output-dir output/rendered --json
```

`qa_pptx.py` checks semantic palette, type scale, title grid, focal-region
containment, primary-exhibit presence, card budget, component/layout consistency
and valid unsigned chart axis IDs in addition to the content checks.

`qa_render.py` converts every slide, checks page count, resolution, blank/overfill
signals and edge ink, records font substitution and creates a montage. A successful
conversion is not final visual approval: inspect the montage at readable size,
then spot-check the file in desktop PowerPoint when compatibility matters.

## 12. Acceptance targets

| Dimension | V2 acceptance target |
|---|---|
| Explicit colors | Semantic palette only; no more than 12 outside map decks |
| Explicit type sizes | Selected delivery-mode scale only; no more than 11 |
| Page-level coordinates | Zero in `pages/page_*.py` |
| Primary analytical pages | One tagged primary exhibit matching the brief |
| Consecutive core layouts | No more than two of the same layout |
| Cards | At or below delivery-mode budget |
| Native chart package | All axis IDs valid UInt32 with resolved cross-axis references |
| Render coverage | Every slide rendered; no blank pages or gross edge clipping |
| Human review | Full montage reviewed plus desktop PowerPoint spot-check where required |

These are floors. Passing them prevents visual entropy; it does not guarantee a
good storyline or sound analysis.
