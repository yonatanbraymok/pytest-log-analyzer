import argparse

from ci.config import ConfigError, load_pipeline
from ci.pipeline import run_pipeline
from ci.report import format_outcome, format_summary


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ci", description="Run the pipeline defined in a TOML file.")
    parser.add_argument("--config", default="ci.toml", help="pipeline file (default: ci.toml)")
    args = parser.parse_args(argv)

    try:
        steps = load_pipeline(args.config)
    except ConfigError as e:
        print(f"config error: {e}")
        return 2

    result = run_pipeline(steps, on_step=lambda outcome: print(format_outcome(outcome), flush=True))
    print()
    print(format_summary(result))
    return 0 if result.passed else 1
