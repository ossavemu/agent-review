"""Command line: `python -m engine review ...` and `python -m engine triage ...`.

Exit codes: 0 pass, 1 fail (or refused by size triage), 2 incomplete.
"""

import argparse
import json
import sys

from . import comment
from .config import Rules
from .diff import matches, parse_diff
from .models import FakeProvider, ModelError, OpenRouterProvider
from .pipeline import review
from .triage import triage


def _read(path: str) -> str:
    if not path:
        return ""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _provider(args):
    if args.fake:
        return FakeProvider(args.fixtures or "")
    return OpenRouterProvider(investigator=args.investigator_model, decision=args.decision_model,
                              adjudicator=args.adjudicator_model)


def _add_model_args(p) -> None:
    p.add_argument("--fake", action="store_true", help="use the offline FakeProvider (no key, no cost)")
    p.add_argument("--fixtures", default="", help="fixture directory for --fake")
    p.add_argument("--investigator-model", default="anthropic/claude-haiku-5.5")
    p.add_argument("--adjudicator-model", default="", help="defaults to the investigator model")
    p.add_argument("--decision-model", default="google/gemini-3-flash-preview")


def cmd_review(args) -> int:
    rules = Rules.load(args.config_dir)
    prior = comment.parse_state(_read(args.prior_comment)) if args.prior_comment else None
    if args.prior_comment and prior is None:
        print("error: --prior-comment has no agent-review state", file=sys.stderr)
        return 2
    try:
        provider = _provider(args)
    except ModelError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rv = review(_read(args.diff), rules, provider, base_dir=args.base_dir, head_dir=args.head_dir,
                pr_body=_read(args.pr_body), head_sha=args.head_sha, prior_state=prior,
                delta_text=_read(args.delta) if prior is not None else None,
                disputes=set(args.dispute), accept_criteria=args.accept_criteria, force_large=args.force_large)
    sys.stdout.write(comment.render(rv))
    return rv.exit_code


def cmd_triage(args) -> int:
    rules = Rules.load(args.config_dir) if args.config_dir else Rules({})
    files = [f for f in parse_diff(_read(args.diff)) if not matches(f.path, rules.ignore)]
    provider = None
    if args.fake or args.gray_model:
        try:
            provider = _provider(args)
        except ModelError as exc:
            print(f"warning: {exc}; GRAY will refuse", file=sys.stderr)
    t = triage(files, rules, provider)
    print(json.dumps({"band": t.band, "review": t.review, "metrics": t.metrics, "reasons": t.reasons,
                      "answers": t.answers, "split": t.split}, indent=2))
    return 0 if t.review else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m engine", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("review", help="run the full pipeline and print the comment")
    r.add_argument("--diff", required=True, help="unified diff of the whole pull request")
    r.add_argument("--base-dir", default="", help="checkout of the base commit (for the ratchet)")
    r.add_argument("--head-dir", default="", help="checkout of the head commit, read as data")
    r.add_argument("--config-dir", required=True, help="rules directory from the BASE branch")
    r.add_argument("--pr-body", default="", help="file with the PR description (screenshot rule)")
    r.add_argument("--head-sha", default="unknown")
    r.add_argument("--prior-comment", default="", help="previous review comment: enables follow-up mode")
    r.add_argument("--delta", default="", help="follow-up: diff since the previously reviewed head")
    r.add_argument("--dispute", action="append", default=[], help="finding key disputed by a collaborator")
    r.add_argument("--accept-criteria", default="", help="sha an admin accepted criteria changes for")
    r.add_argument("--force-large", default="", help="sha an admin forced past size triage")
    _add_model_args(r)
    r.set_defaults(func=cmd_review)

    t = sub.add_parser("triage", help="measure a diff and print the band and split proposal")
    t.add_argument("--diff", required=True)
    t.add_argument("--config-dir", default="")
    t.add_argument("--gray-model", action="store_true", help="ask the decision model in GRAY (needs a key)")
    _add_model_args(t)
    t.set_defaults(func=cmd_triage)

    args = ap.parse_args(argv)
    return args.func(args)
