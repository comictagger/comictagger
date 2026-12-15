from __future__ import annotations

import pathlib
import types
from unittest.mock import MagicMock

import pytest

pytest.importorskip("PyQt6")

from PyQt6 import QtCore  # noqa: E402

from comictaggerlib import taggerwindow  # noqa: E402
from comictaggerlib.resulttypes import Action, MatchStatus, OnlineMatchResults, Result, Status  # noqa: E402


class FakeMatchWindow(QtCore.QObject):
    """Stands in for AutoTagMatchWindow: only the signals TaggerWindow connects to are needed."""

    matched_files = QtCore.pyqtSignal(list)
    finished = QtCore.pyqtSignal(int)
    instances: list[FakeMatchWindow] = []

    def __init__(self, parent, match_set_list, config, talker) -> None:
        super().__init__()
        self.match_set_list = match_set_list
        FakeMatchWindow.instances.append(self)

    def open(self) -> None:
        pass


@pytest.mark.parametrize("remove_after_success", [True, False])
def test_match_window_respects_remove_option(qapp, monkeypatch, remove_after_success):
    monkeypatch.setattr(taggerwindow, "AutoTagMatchWindow", FakeMatchWindow)
    FakeMatchWindow.instances.clear()

    ca = MagicMock()
    ca.path = pathlib.Path("low_confidence.cbz")

    window = MagicMock()
    window.fileSelectionList.get_selected_archive_list.return_value = [ca]

    match_results = OnlineMatchResults()
    match_results.low_confidence_matches.append(
        Result(Action.save, Status.match_failure, ca.path, match_status=MatchStatus.low_confidence_match)
    )
    config = types.SimpleNamespace(internal__remove_archive_after_successful_match=remove_after_success)

    taggerwindow.TaggerWindow.open_auto_tag_match_window(window, match_results, config=config)

    (matchdlg,) = FakeMatchWindow.instances
    assert [ca_ for _, ca_ in matchdlg.match_set_list] == [ca]

    # The user picks a match and its tags are written
    matchdlg.matched_files.emit([ca])

    if remove_after_success:
        window.fileSelectionList.remove_archive_list.assert_called_once_with([ca])
    else:
        window.fileSelectionList.remove_archive_list.assert_not_called()
