import pytest

from ci.config import ConfigError, Step, load_pipeline


def write(tmp_path, text):
    path = tmp_path / "ci.toml"
    path.write_text(text)
    return path


def test_loads_steps_in_order(tmp_path):
    path = write(tmp_path, """
[[step]]
name = "lint"
run = "echo lint"

[[step]]
name = "tests"
run = "echo tests"
""")
    assert load_pipeline(path) == [Step("lint", "echo lint"), Step("tests", "echo tests")]


def test_the_real_ci_toml_is_valid():
    steps = load_pipeline("ci.toml")
    assert [s.name for s in steps][-1] == "tests"


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_pipeline(tmp_path / "nope.toml")


def test_invalid_toml(tmp_path):
    with pytest.raises(ConfigError, match="not valid TOML"):
        load_pipeline(write(tmp_path, "[[step"))


def test_no_steps(tmp_path):
    with pytest.raises(ConfigError, match="at least one"):
        load_pipeline(write(tmp_path, 'title = "empty"'))


@pytest.mark.parametrize("body, message", [
    ('name = "a"', "'run' is required"),
    ('run = "echo"', "'name' is required"),
    ('name = "a"\nrun = ""', "'run' is required"),
    ('name = "a"\nrun = "echo"\nrunn = "typo"', "unknown key"),
])
def test_invalid_step(tmp_path, body, message):
    with pytest.raises(ConfigError, match=message):
        load_pipeline(write(tmp_path, f"[[step]]\n{body}"))


def test_duplicate_names(tmp_path):
    path = write(tmp_path, '[[step]]\nname="a"\nrun="x"\n[[step]]\nname="a"\nrun="y"')
    with pytest.raises(ConfigError, match="duplicate"):
        load_pipeline(path)
