"""Small QtCharts helpers so analytics pages can build a bar/pie/line
chart in one call instead of repeating QtCharts boilerplate. Styled to
match the active theme (transparent background, Inter labels, muted grid
lines) instead of QtCharts' stock look."""

from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QLineSeries, QPieSeries, QValueAxis
from PySide6.QtCore import QMargins, Qt
from PySide6.QtGui import QColor, QFont, QPainter

from core.fonts import load_app_font
from styles.theme import tokens

_SERIES_COLOR_KEYS = ["accent", "accent_secondary", "warning", "success", "error"]


def _series_colors() -> list[str]:
    t = tokens()
    return [t[key] for key in _SERIES_COLOR_KEYS]


def _styled_chart(title: str) -> QChart:
    t = tokens()
    family = load_app_font()

    chart = QChart()
    chart.setBackgroundVisible(False)
    chart.setBackgroundRoundness(0)
    chart.setMargins(QMargins(8, 8, 8, 8))
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignBottom)
    chart.legend().setLabelColor(QColor(t["text_secondary"]))
    chart.legend().setFont(QFont(family, 9))

    title_font = QFont(family, 11)
    title_font.setWeight(QFont.DemiBold)
    chart.setTitleFont(title_font)
    chart.setTitleBrush(QColor(t["text_primary"]))
    chart.setTitle(title)
    return chart


def _style_value_axis(axis: QValueAxis) -> None:
    t = tokens()
    family = load_app_font()
    axis.setLabelsColor(QColor(t["text_secondary"]))
    axis.setLabelsFont(QFont(family, 9))
    axis.setGridLineColor(QColor(t["border"]))
    axis.setLinePenColor(QColor(t["border"]))


def _style_category_axis(axis: QBarCategoryAxis) -> None:
    t = tokens()
    family = load_app_font()
    axis.setLabelsColor(QColor(t["text_secondary"]))
    axis.setLabelsFont(QFont(family, 9))
    axis.setGridLineColor(QColor(t["border"]))
    axis.setLinePenColor(QColor(t["border"]))


def _chart_view(chart: QChart) -> QChartView:
    view = QChartView(chart)
    view.setRenderHint(QPainter.Antialiasing)
    view.setMinimumHeight(260)
    # Safe to use setStyleSheet() here specifically because QChartView is
    # always a leaf widget with no PillButton/QSS-variant descendants - the
    # ancestor-stylesheet cascade issue documented in buttons.py doesn't
    # apply when there's nothing further down the tree to break.
    view.setStyleSheet("background: transparent; border: none;")
    return view


def build_bar_chart(title: str, categories: list[str], series_name: str, values: list[float]) -> QChartView:
    t = tokens()
    bar_set = QBarSet(series_name)
    bar_set.append(values if values else [0])
    bar_set.setColor(QColor(t["accent"]))
    bar_set.setBorderColor(QColor(t["accent"]))
    series = QBarSeries()
    series.append(bar_set)

    chart = _styled_chart(title)
    chart.addSeries(series)

    axis_x = QBarCategoryAxis()
    axis_x.append(categories if categories else ["No data"])
    _style_category_axis(axis_x)
    chart.addAxis(axis_x, Qt.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setLabelFormat("%d")
    _style_value_axis(axis_y)
    max_value = max(values) if values else 0
    axis_y.setRange(0, max(1, max_value))
    chart.addAxis(axis_y, Qt.AlignLeft)
    series.attachAxis(axis_y)

    return _chart_view(chart)


def build_pie_chart(title: str, slices: list[tuple[str, float]]) -> QChartView:
    colors = _series_colors()
    series = QPieSeries()
    series.setHoleSize(0.55)
    non_zero = [(label, value) for label, value in slices if value > 0]
    if not non_zero:
        non_zero = [("No data", 1)]
    for index, (label, value) in enumerate(non_zero):
        pie_slice = series.append(f"{label} ({int(value)})", value)
        pie_slice.setLabelVisible(True)
        pie_slice.setLabelColor(QColor(tokens()["text_secondary"]))
        pie_slice.setBrush(QColor(colors[index % len(colors)]))
        pie_slice.setPen(QColor(tokens()["surface"]))
        pie_slice.setBorderWidth(2)

    chart = _styled_chart(title)
    chart.addSeries(series)
    return _chart_view(chart)


def build_line_chart(title: str, categories: list[str], series_name: str, values: list[float]) -> QChartView:
    t = tokens()
    series = QLineSeries()
    series.setName(series_name)
    pen = series.pen()
    pen.setColor(QColor(t["accent"]))
    pen.setWidthF(2.4)
    series.setPen(pen)
    for index, value in enumerate(values):
        series.append(index, value)

    chart = _styled_chart(title)
    chart.addSeries(series)

    axis_x = QBarCategoryAxis()
    axis_x.append(categories if categories else ["No data"])
    _style_category_axis(axis_x)
    chart.addAxis(axis_x, Qt.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setLabelFormat("%d")
    _style_value_axis(axis_y)
    max_value = max(values) if values else 0
    axis_y.setRange(0, max(1, max_value))
    chart.addAxis(axis_y, Qt.AlignLeft)
    series.attachAxis(axis_y)

    return _chart_view(chart)
