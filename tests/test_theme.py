import plotly.graph_objects as go

from theme import build_css, style_fig


def test_theme_css_uses_complete_light_and_dark_palettes():
    light = build_css()
    dark = build_css(dark=True)

    assert "color-scheme: light;" in light
    assert "--app-bg: #F8FAFC" in light
    assert "color-scheme: dark;" in dark
    assert "--app-bg: #0B1120" in dark
    assert "{{" not in light + dark


def test_plotly_charts_use_the_selected_theme_colors():
    light = style_fig(go.Figure(), dark=False)
    dark = style_fig(go.Figure(), dark=True)

    assert light.layout.font.color == "#0F172A"
    assert light.layout.xaxis.gridcolor == "#E2E8F0"
    assert dark.layout.font.color == "#E2E8F0"
    assert dark.layout.xaxis.gridcolor == "#334155"
    assert dark.layout.hoverlabel.bgcolor == "#151F32"
