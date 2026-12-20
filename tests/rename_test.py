from __future__ import annotations

import pathlib
import shutil
from errno import ENAMETOOLONG
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from comicapi.comicarchive import ComicArchive
from comictaggerlib import filerenamer
from testing.filenames import file_renames, folder_names


@pytest.mark.parametrize(
    "template, move, move_only, smart_cleanup, platform, expected, exception, warnings", file_renames
)
def test_rename(md, template, move, move_only, smart_cleanup, platform, expected, exception, warnings):
    fr = filerenamer.FileRenamer(None, platform=platform)
    fr.set_metadata(md, "cory doctorow #1.cbz")
    fr.move = move
    fr.move_only = move_only
    fr.set_template(template)
    fr.smart_cleanup = smart_cleanup
    with exception:
        assert str(pathlib.PureWindowsPath(fr.determine_name(".cbz"))) == str(pathlib.PureWindowsPath(expected))
    assert fr.warnings == warnings


@pytest.mark.parametrize("inp, result", folder_names)
def test_get_rename_dir(inp, result, cbz):
    assert result() == filerenamer.get_rename_dir(cbz, inp)


def test_batch_rename_continues_after_name_lookup_fails(monkeypatch, tmp_path, tmp_comic):
    pytest.importorskip("PyQt6")
    from comictaggerlib import renamewindow

    first = tmp_comic.path
    second = tmp_path / "second.cbz"
    shutil.copyfile(first, second)
    invalid = tmp_path / "too-long.cbz"
    renamed = tmp_path / "renamed.cbz"
    unique_file = renamewindow.utils.unique_file

    def check_name(path):
        if path == invalid:
            raise OSError(ENAMETOOLONG, "File name too long", str(path))
        return unique_file(path)

    progress = Mock()
    progress.wasCanceled.return_value = False
    report_error = Mock()
    monkeypatch.setattr(renamewindow.utils, "unique_file", check_name)
    monkeypatch.setattr(renamewindow, "center_window_on_parent", Mock())
    monkeypatch.setattr(renamewindow.QtWidgets, "QProgressDialog", Mock(return_value=progress))
    monkeypatch.setattr(renamewindow.QtWidgets, "QDialog", Mock())
    monkeypatch.setattr(renamewindow.OptionalMessageDialog, "critical", report_error)
    window = SimpleNamespace(
        comic_archive_list=[tmp_comic, ComicArchive(second)],
        rename_list=[invalid.name, renamed.name],
        config=[SimpleNamespace(File_Rename__move=False)],
    )

    renamewindow.RenameWindow.accept(window)

    assert first.exists()
    assert not second.exists()
    assert renamed.read_bytes() == first.read_bytes()
    report_error.assert_called_once()
    assert report_error.call_args.args[1] == "Failed to rename 1 files!"
    assert invalid.name in report_error.call_args.args[2]
