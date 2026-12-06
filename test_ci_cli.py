from ci.cli import main


def config(tmp_path, *steps):
    path = tmp_path / "ci.toml"
    path.write_text("".join(f'[[step]]\nname = "{n}"\nrun = "{r}"\n' for n, r in steps))
    return str(path)


def test_exit_code_0_when_pipeline_passes(tmp_path, capsys):
    code = main(["--config", config(tmp_path, ("a", "true"))])
    assert code == 0
    assert "Pipeline PASSED" in capsys.readouterr().out


def test_exit_code_1_when_pipeline_fails(tmp_path, capsys):
    code = main(["--config", config(tmp_path, ("a", "exit 1"), ("b", "true"))])
    out = capsys.readouterr().out
    assert code == 1
    assert "[FAIL] a" in out
    assert "[SKIP] b" in out


def test_exit_code_2_when_config_is_broken(tmp_path, capsys):
    code = main(["--config", str(tmp_path / "missing.toml")])
    assert code == 2
    assert "config error" in capsys.readouterr().out
