import time

from backend import demo_cleanup


def test_expired_workspace(tmp_path, monkeypatch):

    monkeypatch.setattr(
        demo_cleanup, "DEMO_ROOT", tmp_path
    )

    workspace = tmp_path / ("a" * 64)
    workspace.mkdir()

    (workspace / "created_at.txt").write_text(
        str(time.time() - 7200)
    )

    assert demo_cleanup.cleanup_expired_workspaces() == 1
    assert not workspace.exists()


def test_active_workspace(tmp_path, monkeypatch):

    monkeypatch.setattr(
        demo_cleanup, "DEMO_ROOT", tmp_path
    )

    workspace = tmp_path / ("b" * 64)
    workspace.mkdir()

    (workspace / "created_at.txt").write_text(
        str(time.time())
    )

    assert demo_cleanup.cleanup_expired_workspaces() == 0
    assert workspace.exists()


def test_protected_directory(tmp_path, monkeypatch):

    monkeypatch.setattr(
        demo_cleanup, "DEMO_ROOT", tmp_path
    )

    folder = tmp_path / "demo_template"
    folder.mkdir()

    assert demo_cleanup.cleanup_expired_workspaces() == 0
    assert folder.exists()
