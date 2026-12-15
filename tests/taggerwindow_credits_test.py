from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")

from PyQt6 import QtGui, QtWidgets  # noqa: E402

from comicapi import utils  # noqa: E402
from comicapi.genericmetadata import Credit  # noqa: E402
from comictaggerlib.taggerwindow import TaggerWindow  # noqa: E402


class CreditTable(QtWidgets.QWidget):
    """The parts of TaggerWindow that adding and editing credits use"""

    md_attributes = {"credits.primary": 0, "credits.role": 1, "credits.language": 2, "credits.person": 3}

    add_new_credit_entry = TaggerWindow.add_new_credit_entry
    update_credit_primary_flag = TaggerWindow.update_credit_primary_flag
    get_dupe_credit = TaggerWindow.get_dupe_credit
    _update_credit = TaggerWindow._update_credit
    _add_credit = TaggerWindow._add_credit
    _credit_changed = TaggerWindow._credit_changed
    _credit_finished = TaggerWindow._credit_finished
    _credit_added = TaggerWindow._credit_added
    _credit_added_finished = TaggerWindow._credit_added_finished

    def __init__(self, credits: list[Credit]) -> None:
        super().__init__()
        utils.languages()  # the credit editor loads the language list before a credit is saved
        self.twCredits = QtWidgets.QTableWidget(0, 4, self)
        self.actionExit = QtGui.QAction(self)
        for i, credit in enumerate(credits):
            self.add_new_credit_entry(i, credit)

    def update_credit_colors(self) -> None: ...

    def set_dirty_flag(self) -> None: ...

    def rows(self) -> list[tuple[str, str]]:
        return [
            (
                self.twCredits.item(r, self.md_attributes["credits.role"]).text(),
                self.twCredits.item(r, self.md_attributes["credits.person"]).text(),
            )
            for r in range(self.twCredits.rowCount())
        ]

    def press(self, label: str) -> None:
        msg = self.findChildren(QtWidgets.QMessageBox)[-1]
        if label == "Cancel":
            msg.reject()
            return
        button = next(b for b in msg.buttons() if b.text() == label)
        button.click()


alice = Credit("Alice", "Writer")
bob = Credit("Bob", "Artist")
cara = Credit("Cara", "Inker")


@pytest.mark.parametrize(
    "credits, row, button, expected",
    [
        # the matching credit is the last row
        ([alice, bob], 0, "Merge", [("Artist", "Bob")]),
        # the matching credit has a row after it
        ([alice, bob, cara], 0, "Merge", [("Artist", "Bob"), ("Inker", "Cara")]),
        # the matching credit is above the edited row
        ([bob, alice, cara], 1, "Merge", [("Artist", "Bob"), ("Inker", "Cara")]),
        ([alice, bob], 0, "Duplicate", [("Artist", "Bob"), ("Artist", "Bob")]),
        ([alice, bob], 0, "Cancel", [("Writer", "Alice"), ("Artist", "Bob")]),
    ],
)
def test_edit_credit_to_duplicate(qtbot, credits, row, button, expected):
    table = CreditTable(credits)
    qtbot.addWidget(table)

    table._credit_changed(Credit("Bob", "Artist"), row)
    table.press(button)

    assert table.rows() == expected


@pytest.mark.parametrize(
    "button, expected",
    [
        ("Merge", [("Writer", "Alice"), ("Artist", "Bob")]),
        ("Duplicate", [("Writer", "Alice"), ("Artist", "Bob"), ("Artist", "Bob")]),
        ("Cancel", [("Writer", "Alice"), ("Artist", "Bob")]),
    ],
)
def test_add_duplicate_credit(qtbot, button, expected):
    table = CreditTable([alice, bob])
    qtbot.addWidget(table)

    table._credit_added(Credit("Bob", "Artist"))
    table.press(button)

    assert table.rows() == expected
