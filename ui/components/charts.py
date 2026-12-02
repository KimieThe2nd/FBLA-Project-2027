"""Small QtCharts helpers so analytics pages can build a bar/pie/line
chart in one call instead of repeating QtCharts boilerplate."""

from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QLineSeries, QPieSeries, QValueAxis
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter

_SERIES_COLORS = ["#15998C", "#0B1F3A", "#E8734A", "#1E9E6B", "#C98A1F"]


def _styled_chart(title: str) -> QChart:
    chart = QChart()
    chart.setTitle(title)
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignBottom)
    return chart


def _chart_view(chart: QChart) -> QChartView:
    view = QChartView(chart)
    view.setRenderHint(QPainter.Antialiasing)
    view.setMinimumHeight(260)
    return view


def build_bar_chart(title: str, categories: list[str], series_name: str, values: list[float]) -> QChartView:
    bar_set = QBarSet(series_name)
    bar_set.append(values if values else [0])
    series = QBarSeries()
    series.append(bar_set)

    chart = _styled_chart(title)
    chart.addSeries(series)

    axis_x = QBarCategoryAxis()
    axis_x.append(categories if categories else ["No data"])
    chart.addAxis(axis_x, Qt.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setLabelFormat("%d")
    max_value = max(values) if values else 0
    axis_y.setRange(0, max(1, max_value))
    chart.addAxis(axis_y, Qt.AlignLeft)
    series.attachAxis(axis_y)

    return _chart_view(chart)


def build_pie_chart(title: str, slices: list[tuple[str, float]]) -> QChartView:
    series = QPieSeries()
    non_zero = [(label, value) for label, value in slices if value > 0]
    if not non_zero:
        non_zero = [("No data", 1)]
    for index, (label, value) in enumerate(non_zero):
        pie_slice = series.append(f"{label} ({int(value)})", value)
        pie_slice.setLabelVisible(True)
        pie_slice.setBrush(QColor(_SERIES_COLORS[index % len(_SERIES_COLORS)]))

    chart = _styled_chart(title)
    chart.addSeries(series)
    return _chart_view(chart)


def build_line_chart(title: str, categories: list[str], series_name: str, values: list[float]) -> QChartView:
    series = QLineSeries()
    series.setName(series_name)
    for index, value in enumerate(values):
        series.append(index, value)

    chart = _styled_chart(title)
    chart.addSeries(series)

    axis_x = QBarCategoryAxis()
    axis_x.append(categories if categories else ["No data"])
    chart.addAxis(axis_x, Qt.AlignBottom)
    series.attachAxis(axis_x)

    axis_y = QValueAxis()
    axis_y.setLabelFormat("%d")
    max_value = max(values) if values else 0
    axis_y.setRange(0, max(1, max_value))
    chart.addAxis(axis_y, Qt.AlignLeft)
    series.attachAxis(axis_y)

    return _chart_view(chart)
