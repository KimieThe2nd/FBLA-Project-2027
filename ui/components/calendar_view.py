"""A QCalendarWidget wrapper that highlights a given set of ISO dates and
emits the selected date - used for both the volunteer's personal schedule
and the organization's event calendar."""

from PySide6.QtCore import QDate, Signal
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import QCalendarWidget, QVBoxLayout, QWidget


class CalendarView(QWidget):
    date_selected = Signal(str)  # ISO date, "YYYY-MM-DD"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self._handle_clicked)
        layout.addWidget(self.calendar)

        self._highlighted: list[QDate] = []

    def highlight_dates(self, iso_dates) -> None:
        blank = QTextCharFormat()
        for qdate in self._highlighted:
            self.calendar.setDateTextFormat(qdate, blank)
        self._highlighted = []

        # Fixed colors, not theme tokens: QCalendarWidget's date formats are
        # native Qt internals outside the QSS cascade, and this doesn't get
        # recomputed on theme toggle - so these need to read fine on both a
        # light and a dark calendar background at once, not just the active
        # theme at construction time.
        highlight_format = QTextCharFormat()
        highlight_format.setBackground(QColor("#15998C"))
        highlight_format.setForeground(QColor("#FFFFFF"))
        for iso in iso_dates:
            qdate = QDate.fromString(iso, "yyyy-MM-dd")
            if qdate.isValid():
                self.calendar.setDateTextFormat(qdate, highlight_format)
                self._highlighted.append(qdate)

    def selected_date(self) -> str:
        return self.calendar.selectedDate().toString("yyyy-MM-dd")

    def select_date(self, iso_date: str) -> None:
        qdate = QDate.fromString(iso_date, "yyyy-MM-dd")
        if qdate.isValid():
            self.calendar.setSelectedDate(qdate)

    def _handle_clicked(self, qdate: QDate) -> None:
        self.date_selected.emit(qdate.toString("yyyy-MM-dd"))
