from __future__ import annotations

import pathlib
import types
from unittest.mock import MagicMock

import pytest

pytest.importorskip("PyQt6")

from comictaggerlib.autotagprogresswindow import AutoTagThread  # noqa: E402
from comictaggerlib.resulttypes import Action, MatchStatus, OnlineMatchResults, Result, Status  # noqa: E402


def make_archive(name: str) -> MagicMock:
    ca = MagicMock()
    ca.path = pathlib.Path(name)
    ca.is_writable.return_value = True
    ca.get_page.return_value = b""
    return ca


@pytest.mark.parametrize("remove_after_success", [True, False])
def test_remove_only_successful_matches(qapp, remove_after_success):
    good = make_archive("good.cbz")
    no_match = make_archive("no_match.cbz")
    low_confidence = make_archive("low_confidence.cbz")
    write_failure = make_archive("write_failure.cbz")

    results = {
        good.path: Result(Action.save, Status.success, good.path, match_status=MatchStatus.good_match),
        no_match.path: Result(Action.save, Status.match_failure, no_match.path, match_status=MatchStatus.no_match),
        low_confidence.path: Result(
            Action.save,
            Status.match_failure,
            low_confidence.path,
            match_status=MatchStatus.low_confidence_match,
        ),
        write_failure.path: Result(
            Action.save, Status.write_failure, write_failure.path, match_status=MatchStatus.good_match
        ),
    }

    config = types.SimpleNamespace(
        Runtime_Options__tags_read=["cr"],
        internal__remove_archive_after_successful_match=remove_after_success,
    )
    thread = AutoTagThread("", [good, no_match, low_confidence, write_failure], config, MagicMock())
    thread.identify_and_tag_single_archive = lambda ca, match_results: (results[ca.path], match_results)

    emitted: list[tuple[OnlineMatchResults, list]] = []
    thread.autoTagComplete.connect(lambda match_results, to_remove: emitted.append((match_results, to_remove)))

    thread.run()

    assert len(emitted) == 1
    _, archives_to_remove = emitted[0]
    if remove_after_success:
        assert archives_to_remove == [good]
    else:
        assert archives_to_remove == []
