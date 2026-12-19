"""Reusable UI widgets for the Metalstorm dashboard."""

from metalstorm.ui.widgets.aircraft_art import AircraftArtFrame, AircraftThumbnail, FormPipsWidget
from metalstorm.ui.widgets.aircraft_inspector import AircraftInspectorPanel
from metalstorm.ui.widgets.animations import RadarWidget, ScanProgressBar
from metalstorm.ui.widgets.cards import HighlightCard, KpiCard
from metalstorm.ui.widgets.charts import RadarCompareChart, TrendChartWidget
from metalstorm.ui.widgets.hud_icons import HudCornerFrame, HudIcon, icon_kind_for_section, icon_kind_for_stat
from metalstorm.ui.widgets.table_items import SortableItem

__all__ = [
    "AircraftArtFrame",
    "AircraftInspectorPanel",
    "AircraftThumbnail",
    "FormPipsWidget",
    "HighlightCard",
    "HudCornerFrame",
    "HudIcon",
    "KpiCard",
    "RadarCompareChart",
    "RadarWidget",
    "ScanProgressBar",
    "SortableItem",
    "TrendChartWidget",
    "icon_kind_for_section",
    "icon_kind_for_stat",
]
