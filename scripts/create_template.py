"""Generate a reusable consulting template PPTX."""
import argparse
from pathlib import Path
import sys
from pptx import Presentation
from pptx.util import Cm

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.consulting_layouts import (
    SLIDE_W,
    SLIDE_H,
    cover_page,
    section_divider,
    add_action_title,
    add_footer,
    exec_summary_block,
    three_column_cards,
    before_after_split,
    key_takeaway_banner,
)
from scripts.consulting_shapes import (
    add_textbox,
    native_chart,
    cagr_annotation,
    dense_table,
    driver_tree,
    hero_metric_card,
    chevron_process_flow,
)
from scripts.architecture_helpers import layered_architecture, capability_map


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def generate(output=ROOT / "assets" / "consulting_template.pptx"):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)

    # Slide 1: Cover
    slide = blank(prs)
    cover_page(slide, "Deck title states the decision or recommendation", "Subtitle / client / date", "Client name", "YYYY-MM-DD")

    # Slide 2: Executive Summary
    slide = blank(prs)
    add_action_title(slide, "Executive summary synthesizes the answer in three to four decision-relevant messages")
    exec_summary_block(slide, [
        ("Context", "Write the most important situational insight here.", ["Supporting point one with evidence", "Supporting point two with quantification"]),
        ("Implication", "Write the business implication and decision requirement here.", ["Impact on operating model", "Resource and investment requirement"]),
        ("Next Step", "Outline the immediate wave 1 approval request.", ["Approval milestone", "Exit gate criteria"]),
    ])
    add_footer(slide, 2, "Source / calculation basis")

    # Slide 3: Section Divider
    slide = blank(prs)
    section_divider(slide, 1, "Section title is a conclusion, not a topic label", ["Context & Diagnosis", "Strategic Options", "Implementation Roadmap"], 0)
    add_footer(slide, 3)

    # Slide 4: Single Chart + Insight Rail
    slide = blank(prs)
    add_action_title(slide, "A single chart page uses the chart to prove the action title")
    native_chart(slide, "combo", ["FY2022", "FY2023", "FY2024", "FY2025"], [("Revenue ($m)", [40, 55, 75, 100])], 1.4, 3.2, 20.5, 9.5, secondary_series=[("Growth (%)", [15, 20, 25, 30])], value_format="#,##0", secondary_value_format='0"%"')
    cagr_annotation(slide, 40, 100, 3, 2.5, 4.2, 18.0, 4.2)
    add_textbox(slide, "Key implications", 23.0, 3.2, 8.5, 0.5, size=11, bold=True)
    add_textbox(slide, "• 35.7% CAGR over 3 years proves accelerating adoption across segments.\n• Secondary growth curve indicates sustainable scaling with controlled CAC.\n• Decision: Proceed with platform investments to capture forecast demand.", 23.0, 3.9, 8.5, 6.0, size=9.5)
    key_takeaway_banner(slide, "Platform consolidation is required before FY2025 volume doubles current capacity.", y=15.0, h=1.8)
    add_footer(slide, 4, "Historical operations baseline; team calculation")

    # Slide 5: 3-Column Pillar Cards
    slide = blank(prs)
    add_action_title(slide, "Three strategic pillars deliver end-to-end operational transformation")
    three_column_cards(
        slide,
        [
            {
                "title": "Pillar 1: Modernize Core",
                "subtitle": "Platform Foundation",
                "tag": "Wave 1",
                "highlight": True,
                "points": [
                    "Migrate 12 mission-critical workloads",
                    "Establish automated CI/CD pipeline",
                    "Target 99.99% system availability",
                ],
            },
            {
                "title": "Pillar 2: Scale AI Pilots",
                "subtitle": "Workflow Intelligence",
                "tag": "Wave 2",
                "points": [
                    "Deploy top 3 enterprise use cases",
                    "Integrate enterprise knowledge mesh",
                    "Target 25%+ labor hours saved",
                ],
            },
            {
                "title": "Pillar 3: Governance & Org",
                "subtitle": "Operating Model",
                "tag": "Enabler",
                "points": [
                    "Establish central AI CoE and spoke teams",
                    "Define Responsible AI risk gates",
                    "Implement value realization tracking",
                ],
            },
        ],
        y=3.2,
        h=13.0,
    )
    add_footer(slide, 5, "Strategic roadmap framework")

    # Slide 6: As-Is vs To-Be Transformation Split
    slide = blank(prs)
    add_action_title(slide, "Operating model shifts from fragmented silos to unified platform delivery")
    before_after_split(
        slide,
        [
            "Fragmented toolchains across 8 business units",
            "Manual review workflows with 4-day turnaround",
            "High defect rate and redundant license spend",
            "Siloed data with limited cross-functional visibility",
        ],
        [
            "Unified cloud-native platform with standardized SDKs",
            "Automated review pipelines delivering same-day turnaround",
            "Integrated quality gates reducing defect rate by 40%",
            "Shared enterprise data fabric enabling real-time insights",
        ],
        y=3.2,
        h=13.0,
    )
    add_footer(slide, 6, "Operating model assessment")

    # Slide 7: Quantified Driver Tree
    slide = blank(prs)
    add_action_title(slide, "Three-year $24m TCO decomposes into platform, data and delivery components")
    driver_tree(
        slide,
        {
            "label": "Total 3-Year TCO",
            "value": 24,
            "prefix": "$",
            "unit": "m",
            "children": [
                {
                    "label": "Platform Infrastructure",
                    "value": 8,
                    "prefix": "$",
                    "unit": "m",
                    "operator": "+",
                    "highlight": True,
                },
                {
                    "label": "Data & Integrations",
                    "value": 6,
                    "prefix": "$",
                    "unit": "m",
                    "operator": "+",
                },
                {
                    "label": "Delivery & Migration",
                    "value": 7,
                    "prefix": "$",
                    "unit": "m",
                    "operator": "+",
                },
                {
                    "label": "Change & Training",
                    "value": 3,
                    "prefix": "$",
                    "unit": "m",
                    "operator": "+",
                },
            ],
        },
        x=1.4,
        y=3.2,
        w=20.5,
        h=9.5,
        node_w=4.2,
        node_h=1.25,
    )
    add_textbox(slide, "Value concentration", 23.5, 3.2, 8.5, 0.5, size=11, bold=True)
    add_textbox(slide, "• Platform ($8m) and delivery ($7m) constitute 62.5% of total investment.\n• Change management ($3m) is funded concurrently to ensure high adoption rates.\n• Recommendation: Phase funding releases by delivery milestone.", 23.5, 3.9, 8.5, 6.0, size=9.5)
    key_takeaway_banner(slide, "TCO payback is achieved within 18 months based on $18m net cumulative benefit.", y=15.0, h=1.8)
    add_footer(slide, 7, "Cost model and architecture estimates")

    # Slide 8: Layered Architecture with Side Governance Pillar
    slide = blank(prs)
    add_action_title(slide, "Target architecture separates channels, orchestration, data and controls")
    layered_architecture(
        slide,
        [
            ("Experience", ["Customer Portal", "Advisor Workbench", "Mobile App"]),
            ("Orchestration", ["Workflow Engine", "Policy Enforcement", "Tool Routing"]),
            ("Knowledge", ["Semantic Index", "Enterprise Data Fabric", "Feature Store"]),
            ("Intelligence", ["Foundation Models", "Fine-tuned SLMs", "Prompt Registry"]),
        ],
        1.4,
        3.2,
        30.5,
        12.0,
        side_pillars=[
            {
                "title": "Security & Governance",
                "width": 5.0,
                "components": ["Zero Trust IAM", "Data Loss Prevention", "Audit & Observability"],
            }
        ],
    )
    add_footer(slide, 8, "Target enterprise architecture")

    # Slide 9: Capability Maturity Map with Level 0-5 Legend
    slide = blank(prs)
    add_action_title(slide, "Capability maturity prioritizes core data engineering and model evaluation")
    capability_map(
        slide,
        [
            ("Data Platform", [("Ingestion", 4, "Automated"), ("Lineage", 3, "Defined"), ("Quality", 2, "Repeatable")]),
            ("AI Engineering", [("Fine-tuning", 3, "Defined"), ("Evaluation", 2, "Repeatable"), ("Deployment", 4, "Managed")]),
            ("Operations", [("Monitoring", 4, "Managed"), ("Incident Mgt", 3, "Defined"), ("Cost Tracking", 2, "Repeatable")]),
            ("Governance", [("Access Control", 4, "Managed"), ("Responsible AI", 2, "Repeatable"), ("Audit Log", 4, "Managed")]),
        ],
        1.4,
        3.5,
        30.5,
        11.5,
        show_legend=True,
    )
    add_footer(slide, 9, "Capability maturity assessment")

    # Slide 10: Phased Delivery Roadmap & Gates
    slide = blank(prs)
    add_action_title(slide, "Implementation roadmap commits 3 waves across 54 systems with strict exit gates")
    dense_table(
        slide,
        ["Wave", "Focus & Scope", "Systems", "Investment", "Exit Gate KPI"],
        [
            ["Wave 1 (M1-M6)", "Core platform and top 3 use cases", "12 systems", "$2.4m", "70% adoption & 99.9% uptime"],
            ["Wave 2 (M7-M12)", "Enterprise rollout and business spokes", "18 systems", "$3.1m", "85% adoption & $6m run-rate saving"],
            ["Wave 3 (M13-M18)", "Autonomous optimization & advanced workflows", "24 systems", "$4.0m", "95% adoption & full self-service"],
        ],
        1.4,
        3.2,
        30.4,
        6.5,
        column_widths=[0.18, 0.36, 0.14, 0.14, 0.18],
        highlight_rows=[0],
        numeric_columns=[2, 3],
        font_size=9.5,
    )
    chevron_process_flow(
        slide,
        [
            ("Wave 1", "Foundation", "Deploy core & pilots"),
            ("Wave 2", "Expansion", "Scale 18 systems"),
            ("Wave 3", "Maturity", "Enterprise autonomy"),
        ],
        1.4,
        10.5,
        30.4,
        3.8,
        active_step=0,
    )
    add_footer(slide, 10, "Delivery master plan")

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)
    print(output)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate the reusable consulting template PPTX")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "assets" / "consulting_template.pptx",
        help="Output PPTX path",
    )
    args = parser.parse_args(argv)
    generate(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

