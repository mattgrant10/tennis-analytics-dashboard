from dashboard.views.historical import render_historical_view
from dashboard.views.home import render_home_view
from dashboard.views.live_match import render_live_match_view
from dashboard.views.player_comparison import render_player_comparison_view
from dashboard.views.synthetic_lab import render_synthetic_lab_view
from dashboard.views.tournament import render_tournament_view

__all__ = [
    "render_home_view",
    "render_live_match_view",
    "render_player_comparison_view",
    "render_tournament_view",
    "render_historical_view",
    "render_synthetic_lab_view",
]