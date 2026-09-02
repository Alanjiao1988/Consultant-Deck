# Firm-style notes

These are directional style cues and theme presets supported by `assets/theme.json` and `scripts/consulting_shapes.py`.

## McKinsey-like (`preset: "mckinsey"`)

- **Color Palette**: Primary Deep Navy (`#1F3864`), Accent Crimson (`#C00000`), Clean Slate Neutral (`#595959`), Light Fill (`#F4F5F7`), Tint (`#D6DEEC`).
- **Core Principles**: Very strong action titles and pyramid logic.
- **Visual Features**: High information density, clear source lines, waterfall charts with dotted cascade connectors, dense data tables with clear numeric column alignment.
- **Works best for**: Executive decision decks, board reviews, cost optimization, investment evaluation.

## BCG-like (`preset: "bcg"`)

- **Color Palette**: Primary Emerald / Forest Green (`#004D40`), Accent Warm Amber (`#E65100`), Slate Neutral (`#546E7A`), Light Fill (`#ECEFF1`), Tint (`#C8E6C9`).
- **Core Principles**: Market structure, portfolio dynamics, strategic options.
- **Visual Features**: Strong use of 2x2 matrices, market segmentation funnels, driver trees with operators, growth-share comparison bars.
- **Works best for**: Corporate strategy, market entry, portfolio prioritization, business model transformation.

## Bain-like (`preset: "bain"`)

- **Color Palette**: Primary Bain Crimson (`#CC0000`), Accent Deep Navy (`#1F3864`), Dark Charcoal Neutral (`#424242`), Light Fill (`#F5F5F5`), Tint (`#FFCDD2`).
- **Core Principles**: Direct, practical, recommendation-forward pages.
- **Visual Features**: Bold hero metric cards with trend pill badges, before-and-after comparison splits, clear hurdle and payback callout banners.
- **Works best for**: Commercial strategy, operating improvement, private equity diligence, post-merger integration.

## Modern Tech / Digital Transformation (`preset: "tech"`)

- **Color Palette**: Primary Slate Navy (`#0F172A`), Accent Electric Blue (`#0284C7`), Neutral Slate (`#475569`), Light Fill (`#F8FAFC`), Tint (`#BAE6FD`).
- **Core Principles**: Technology transformation, cloud/AI architecture, agile operating models.
- **Visual Features**: Layered architectures with cross-cutting governance pillars, capability maps with level 0-5 maturity legends, horizontal chevron process flows.
- **Works best for**: Cloud migration, Enterprise AI roadmap, data platform architecture, cybersecurity governance.

## Applying Presets in Python

```python
from scripts.consulting_shapes import apply_theme

# Apply BCG theme tokens
apply_theme("bcg")

# Or McKinsey theme
apply_theme("mckinsey")
```

