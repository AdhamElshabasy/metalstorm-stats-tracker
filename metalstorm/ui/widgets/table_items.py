"""Numeric-aware sortable QTableWidgetItem."""

from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import QTableWidgetItem


class SortableItem(QTableWidgetItem):
    """Table item that sorts by an explicit numeric or string sort key."""

    def __init__(self, text: str, sort_key: Any = None) -> None:
        super().__init__(text)
        self._sort_key = text.lower() if sort_key is None else sort_key

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, SortableItem):
            try:
                return self._sort_key < other._sort_key
            except TypeError:
                return str(self._sort_key) < str(other._sort_key)
        return super().__lt__(other)
