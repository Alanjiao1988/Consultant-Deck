# Executable visual profiles

These profiles are non-branded starting points. They translate directional style
requests into semantic token and layout choices; they do not reproduce any firm's
proprietary template.

Select one profile in `briefs.yaml`; `apply_visual_profile()` applies its validated
theme override.
Page modules still use semantic roles only.

| Profile | Best fit | Token overrides | Layout bias | Avoid |
|---|---|---|---|---|
| `analytical_blue` | Board, diligence, performance | Default navy primary, red threshold accent, compact pre-read scale | `chart_rail`, `table_focus`, `comparison_split` | Decorative cards, gradients |
| `strategy_editorial` | Strategy, market structure | Dark charcoal text, restrained deep-blue primary, one warm accent, more surface whitespace | `full_exhibit`, `matrix_insights`, `decision_close` | Overusing 2x2s without data |
| `value_delivery` | Commercial and operating improvement | Strong positive/negative semantics, compact tables, prominent hero metrics | `hero_metric`, `benchmark_bar`, `roadmap` | Unsupported uplift callouts |
| `technology_systems` | Cloud, AI, data, security | Cool primary, bounded layer fills, thin connector rules | `architecture`, `roadmap`, `decision_close` | Box-and-arrow pages without decisions or targets |
| `workshop_neutral` | Facilitated working session | Workshop type scale, neutral surfaces, one accent for prompts | `comparison_split`, `matrix_insights`, writable variants | Dense pre-read copy |

## Override contract

An override may change only declared theme keys. It must retain semantic names and
pass `assets/theme.schema.json` plus `scripts/theme.py` validation.

Example:

```json
{
  "name": "Project strategy editorial",
  "colors": {
    "primary": "#243447",
    "accent": "#B45F06",
    "text": "#262626",
    "secondary_text": "#595959",
    "line": "#D9D9D9",
    "fill": "#F4F4F2"
  }
}
```

Merge the fragment into a complete project-local v2 theme and validate it. Do not
commit a client-branded override or client assets to this public repository.

## Translation from common style language

| User phrase | Executable interpretation |
|---|---|
| “Very executive / minimal” | `live_pitch`, larger type scale, one exhibit, detail in appendix |
| “Data-heavy consulting” | `pre_read`, table/chart layouts, direct labels, compact sources |
| “More strategic” | Stronger comparison/matrix logic and implication rails—not more decoration |
| “More implementation-oriented” | Architecture/roadmap layouts with owners, gates, dependencies and targets |
| “More premium” | Tighter alignment, fewer colors, stronger hierarchy and more intentional whitespace |
| “Like firm X” | Choose the nearest profile, then ask for or inspect an authorized template if fidelity matters |

Visual profile selection never changes evidence, quantification or density gates.
