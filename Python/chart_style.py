"""Shared colours for the quarterly and customer pages. The first three are safe for colour-blind readers."""
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
RED, GRAY = "#dc3c3d", "#8a8a8a"
COMPANY_COLORS = {"Amazon": BLUE, "Zomato": ORANGE, "Swiggy": AQUA, "Nykaa": YELLOW}
BLUE_SCALE = [[0, "#eaf3fe"], [0.5, "#519ced"], [1, "#0e3d7e"]]


def tidy(fig, y_title=None, height=380):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=50, b=10), hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title_text=""),
    )
    fig.update_xaxes(title_text=None, showgrid=False)
    fig.update_yaxes(title_text=y_title)
    return fig
