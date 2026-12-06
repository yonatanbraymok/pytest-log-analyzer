import os
import stat


def test_pre_commit_hook_is_executable_with_a_shebang():
    # Git silently ignores a hook without the executable bit, so guard it with a test.
    path = "hooks/pre-commit"
    assert os.stat(path).st_mode & stat.S_IXUSR
    with open(path) as f:
        assert f.readline().startswith("#!")


def test_pre_commit_hook_runs_the_engine():
    with open("hooks/pre-commit") as f:
        assert "python3 -m ci" in f.read()
