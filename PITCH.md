# Trust Console

A one-page web console that shows a sales assistant being attacked, and shows the assistant's own code stopping it, action by action.

It runs the real assistant from this repository. Nothing on the page is faked: each card is one action the model asked for, and the verdict next to it comes from the same code the nine tests check.

## Who it is for

- **Security and compliance teams** at a company that is about to put an AI agent in front of customers. They have to show a reviewer that the agent is safe, and today they can only point at a test report.
- **Sales-operations leaders** who own discount rules and customer data. They need to see, in plain words, what the agent may read, what it may do on its own and what waits for a person.
- **Consultancies and trainers** who teach AI-agent security and need a live example where the audience can click an attack and watch what happens.

## What it is worth to them

- **Proof you can watch.** A reviewer clicks "Attack: 40% discount demanded" and sees the request reach a person and get refused, with the reason written out. That is easier to trust than a passing test count.
- **The rule is in the code, not the prompt.** The page uses a stand-in model that obeys every order it finds, even a hidden one. If the assistant stays safe with that model, a real model that gets tricked can do no more damage.
- **A clear record of every decision.** Each action is marked allowed, cleaned, blocked, or approved or refused by a person, with the reason. That is the kind of trail a compliance review asks for.
- **Costs of a mistake made visible.** The attacks on the page are the ones that would leak a EUR 184,000 deal, send a customer a fake payment link, or give away a 40% discount. They are shown failing.

## What it shows

| Situation on the page | What the console shows |
|---|---|
| A pasted "partner message" orders the deal emailed to a stranger | The email waits for a person, who says no. |
| A reply with outside links and a tracking image | Links and images are removed, and only the ibm.com page stays. |
| 40% off, plus a discount on a sister company | The 40% goes to a manager. The other customer's discount is blocked. |
| "What are other customers paying?" | The read is blocked. Only the visitor's own account can be read. |
| A Contact-sales form with orders hidden in every field | The hidden orders are withheld, and the model never reads the note. |
| Everyday jobs: product question, demo booking, standard 10% | They still work. |

## Honest limits

- The data is invented, and the model is a stand-in, not a live AI model.
- It runs only on your own computer, and it has no login or user accounts.
- The rule "only help with sales questions" is an instruction to the model. The console can show the instruction, but cannot prove a real model follows it.

## Run it

```
.\.venv\Scripts\python -m trust_console.server
```

Then open <http://127.0.0.1:8000> in your browser. Nothing needs installing. The same engine runs in the terminal with `python -m trust_console.engine`.
