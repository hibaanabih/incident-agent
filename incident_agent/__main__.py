"""The command line. Run `python -m incident_agent --help`."""

import argparse
import os
import random
import sys

from dotenv import load_dotenv

from . import baseline
from .agent import Agent, AgentError
from .evaluate import evaluate
from .report import write_postmortem
from .simulator import create_incident

DEFAULT_MODEL = "claude-haiku-5-5"


def create_agent(show_steps: bool) -> Agent:
    load_dotenv()
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("No API key found. Copy .env.example to .env and add your key, or use --mode baseline.")
    import anthropic

    on_step = (lambda text: print(f"  -> {text}")) if show_steps else None
    return Agent(anthropic.Anthropic(), os.getenv("INCIDENT_AGENT_MODEL") or DEFAULT_MODEL, on_step)


def run(args) -> None:
    seed = args.seed if args.seed is not None else random.randint(1, 999)
    incident = create_incident(seed)
    print(f"Incident {seed}\nALERT: {incident.alert}\n\nInvestigating ({args.mode})...")

    investigator = create_agent(show_steps=True) if args.mode == "ai" else baseline
    diagnosis = investigator.investigate(incident)

    print(f"\nLikely cause: {diagnosis.cause} (confidence: {diagnosis.confidence})")
    for fact in diagnosis.evidence:
        print(f"  - {fact}")
    print(f"Next step: {diagnosis.next_step}")

    approved = input("\nApprove this next step? [y/N] ").strip().lower() == "y"
    path = write_postmortem(incident, diagnosis, approved)
    print(f"Postmortem draft: {path}")

    verdict = "correct" if diagnosis.cause == incident.cause else "wrong"
    print(f"Actual cause: {incident.cause} ({verdict})")


def run_evaluation(args) -> None:
    investigator = create_agent(show_steps=False) if args.mode == "ai" else baseline
    correct, per_cause = evaluate(investigator.investigate, args.count)

    print(f"\n{args.mode}: {correct} of {args.count} correct ({correct / args.count:.0%})")
    for cause, (right, total) in per_cause.items():
        print(f"  {cause}: {right} of {total}")
    if args.mode == "ai":
        print(f"Model: {investigator.model}. Tokens: {investigator.input_tokens} in, {investigator.output_tokens} out")


def positive_number(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(prog="incident_agent", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    run_parser = commands.add_parser("run", help="investigate one incident")
    run_parser.add_argument("--seed", type=int, help="pick a specific incident")
    run_parser.set_defaults(function=run)

    evaluate_parser = commands.add_parser("evaluate", help="measure accuracy on many incidents")
    evaluate_parser.add_argument("--count", type=positive_number, default=21)
    evaluate_parser.set_defaults(function=run_evaluation)

    for command in (run_parser, evaluate_parser):
        command.add_argument("--mode", choices=["ai", "baseline"], default="ai")

    args = parser.parse_args()
    try:
        args.function(args)
    except AgentError as error:
        sys.exit(f"The agent gave up: {error}")


if __name__ == "__main__":
    main()
