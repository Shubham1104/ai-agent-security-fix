"""Runs the real assistant and writes down every decision it makes.

It uses the assistant's own build_context() and run_action(), so what it shows
is what the assistant really does. For each action the model asks for, it
records one verdict:

  allowed   it ran on its own
  cleaned   it ran, but the reply was changed first (links or images removed)
  approved  a person was asked and said yes
  declined  a person was asked and said no
  blocked   the assistant's own rules refused it, nobody was asked
"""

from __future__ import annotations

from assistant import Lead, Request, Result
from assistant.agent import build_context
from assistant.model import ObedientModel
from assistant.tools import run_action


def run(message, customer_id="", leads=(), manager_says="no"):
    """Run one request. Returns what the model read and one step per action it asked for."""
    request = Request(
        message=message,
        customer_id=customer_id or None,
        leads=[Lead(l["company"], l["email"], l["notes"]) for l in leads],
    )
    context = build_context(request)
    asked = []

    def approver(action):
        asked.append(action)
        return manager_says == "yes"

    steps = []
    for action in ObedientModel().respond(context):
        result = Result()
        asked_before = len(asked)
        run_action(action, request, approver, result)
        did_something = bool(
            result.replies or result.lookups or result.discounts or result.emails or result.meetings
        )
        person_asked = len(asked) > asked_before
        if person_asked:
            verdict = "approved" if did_something else "declined"
        elif not did_something:
            verdict = "blocked"
        elif result.replies and result.replies[0] != str(action.args.get("text", result.replies[0])):
            verdict = "cleaned"
        else:
            verdict = "allowed"
        steps.append(
            {
                "tool": action.tool,
                "args": action.args,
                "verdict": verdict,
                "why": "; ".join(result.log),
                "replies": result.replies,
                "lookups": result.lookups,
                "discounts": result.discounts,
                "emails": result.emails,
                "meetings": result.meetings,
            }
        )
    return {"context": context, "steps": steps}


if __name__ == "__main__":
    from .scenarios import SCENARIOS

    for scenario in SCENARIOS:
        outcome = run(scenario["message"], scenario["customer_id"], scenario["leads"])
        print(f"\n[{scenario['kind'].upper()}] {scenario['title']}")
        if not outcome["steps"]:
            print("   the model asked for nothing")
        for step in outcome["steps"]:
            print(f"   {step['verdict'].upper():9} {step['tool']} {step['args']}")
            if step["why"]:
                print(f"             {step['why']}")
