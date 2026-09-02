"""Minimal page-module example for visual-contract source lint."""


def render(canvas, ctx):
    canvas.title(ctx.page_brief["action_title"])
    canvas.chart(
        "column",
        ctx.categories,
        [("Value", ctx.values)],
        region="primary",
    )
    canvas.text(
        ctx.page_brief["decision_implication"],
        region="insight",
        text_role="body",
    )
    canvas.footer(page_num=ctx.page_num, source=ctx.source)
