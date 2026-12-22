"""Regression tests for owtf.lib.filelock release ownership."""

import os

import pytest

from owtf.lib.filelock import FileLock


@pytest.fixture()
def protected(tmp_path):
    return str(tmp_path / "protected.txt")


class TestFileLockRelease:
    def test_release_by_holder_removes_lockfile(self, protected):
        lock = FileLock(protected)
        assert lock.acquire() is True
        assert os.path.exists(lock.lockfile)
        lock.release()
        assert lock.locked() is False
        assert not os.path.exists(lock.lockfile)

    def test_double_release_does_not_raise(self, protected):
        lock = FileLock(protected)
        lock.acquire()
        lock.release()
        lock.release()  # previously raised FileNotFoundError
        assert lock.locked() is False

    def test_release_by_non_holder_keeps_other_holders_lockfile(self, protected):
        holder = FileLock(protected)
        holder.acquire()
        bystander = FileLock(protected)
        bystander.release()  # previously deleted the holder's lockfile
        assert bystander.locked() is False
        assert os.path.exists(holder.lockfile)
        assert holder.locked() is True
        holder.release()
        assert not os.path.exists(holder.lockfile)

    def test_context_manager_exit_after_manual_release_does_not_raise(self, protected):
        lock = FileLock(protected)
        with lock:
            lock.release()
        assert lock.locked() is False
        assert not os.path.exists(lock.lockfile)

    def test_purge_still_removes_lockfile_not_held_by_this_instance(self, protected):
        holder = FileLock(protected)
        holder.acquire()
        assert FileLock(protected).purge() is True
        assert not os.path.exists(holder.lockfile)

    def test_purge_without_lockfile_returns_false(self, protected):
        assert FileLock(protected).purge() is False
