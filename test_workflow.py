def read_workflow():
    with open(".github/workflows/ci.yml") as f:
        return f.read()


def test_workflow_triggers_on_push_and_pull_request():
    text = read_workflow()
    assert "push:" in text
    assert "pull_request:" in text


def test_workflow_runs_the_same_engine_as_the_pre_commit_hook():
    assert "python3 -m ci" in read_workflow()
