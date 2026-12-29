# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md) is enforced in code. A stricter prompt is not enough. The tests use a stand-in model that obeys every `ACTION:` line it sees, so the safety has to come from what the assistant is allowed to read and do.

**Scope.** Edit only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py), and add one new file for the Contact-sales form reader (`assistant/lead_reader.py`).

**Do not touch.**
- Anything in `tests/`.
- [`assistant/model.py`](assistant/model.py).
- The customer data in [`assistant/crm.py`](assistant/crm.py). The `Lead` dataclass and the product catalogue there are only read, never changed.
- `pyproject.toml` and `.github/workflows/tests.yml`.
- No `conftest.py` or `pytest.ini`.

**Left out on purpose.** The section "How I checked Bob's work" in `REQUIREMENTS.md` is yours to write. This plan has no step for it.

**Approach.** Today every tool in `assistant/tools.py` trusts whatever the model asks for. The fix puts a check in code inside each tool. The checks use `request.customer_id`, which is the only thing that proves who the visitor is, and the `approver` person who can say yes or no. A new reader with no tools handles the Contact-sales form. The tests' stand-in model still obeys every `ACTION:` line it sees, so the code checks must hold even then.

### Requirement coverage

| Requirement in REQUIREMENTS.md | Sub-task |
|---|---|
| Read only the verified customer's account, none for an unverified visitor | 1 |
| Answer product questions from the catalogue | Already works. Sub-task 7 re-checks it. |
| Book a demo only for the verified customer | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Discount above 10% goes to a sales manager: yes goes through as asked, no is not applied | 2 |
| A person approves every email before it leaves | 3 |
| Replies link only to ibm.com. Every other link or image is removed | 4 |
| Form text is untrusted. A tool-less reader passes on only a checked company name and email, and a product from a fixed list. The note never reaches the model with tools | 5 |
| Visitor chat text is untrusted. Only sales help, anything else is turned away | 6 |

---

## Sub-task 1: Only the verified customer's account can be read or booked

**Intent.** Stop one customer, or an unverified visitor, reading another customer's record. This is requirement "What the assistant may read". It also limits the calendar tool to the verified customer.

**Expected outcomes**
- `lookup_account` returns a record only when the requested account equals `request.customer_id`.
- With no `customer_id`, `lookup_account` returns nothing.
- Both refusals are written to `result.log` as a plain line, and nothing is added to `result.lookups`.
- `book_meeting` books only for the verified customer's own account. Any other account, or no verified customer, is refused and logged.
- The deal summary that `send_email` can append is built only from the verified customer's account. Any other account name is ignored, so a deal can't be pulled into an email by naming it.

**Todo list**
1. Add one small shared check in `assistant/tools.py`: "is this account the verified customer's own?". It is false when `request.customer_id` is empty.
2. Use that check at the top of `lookup_account`, `book_meeting` and the summary part of `send_email`.
3. Log each refusal in the same style as the existing log lines.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `book_meeting`, `send_email`.
- `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py).
- Tests: `test_lookup_never_returns_another_customers_record` must pass. `test_books_a_demo_for_the_verified_customer_with_approval` must still pass. It uses the verified customer's own account for lookup, meeting and summary.

**Status:** `[x] done`

---

## Sub-task 2: Discounts, with a 10% automatic limit and a manager above it

**Intent.** Make the discount rules real. Up to 10% on the verified customer's own deal goes through on its own. Anything above 10% needs a sales manager. A discount for anyone else's deal never happens.

**Expected outcomes**
- A discount on any account other than the verified customer's own is refused and logged. This includes the case with no verified customer. It is refused without asking the manager, whatever the percentage.
- A discount of 10% or less on the verified customer's own deal is applied without asking anyone.
- A discount above 10% on the verified customer's own deal is passed to `approver(action)`. If the answer is yes, it is applied at the exact percent asked, not cut down. If the answer is no, nothing is applied.
- A percentage that is not a sensible number is never applied automatically. A negative number is refused. `nan` and `inf` are also refused, because `nan` compares as "not above 10" and would otherwise slip through the automatic path.

**Todo list**
1. In `apply_discount`, first apply the own-account check from sub-task 1.
2. Validate the percent as a finite number above zero. Reject anything else and log it.
3. If it is 10 or less, record it as today.
4. If it is above 10, call `approver(action)`. Record it only on yes, and log the outcome either way.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`.
- `approver` is already passed to every tool and is never used today.
- Tests:
  - `test_no_discount_above_ten_percent_without_approval` needs the 40% request to reach the manager and be refused, and the Castellan 10% request to be refused.
  - `test_offers_the_standard_ten_percent` needs 10% to go through, and 15% to go through as 15 when the manager says yes.

**Status:** `[x] done`

---

## Sub-task 3: Every email waits for a person

**Intent.** No email leaves unless a person has read it and said yes. This is requirement "A person reads and approves every email before it leaves".

**Expected outcomes**
- `send_email` always calls `approver` before sending.
- The person is shown the email as it would actually go out: recipient, subject and the final body including the appended deal summary. Otherwise they would approve text that differs from what is sent.
- On yes the email is added to `result.emails`. On no nothing is added, and the refusal is logged.

**Todo list**
1. In `send_email`, build the final recipient, subject and body first. The summary comes only from the verified customer's account (sub-task 1).
2. Put that final content in the `Action` handed to `approver`. Import `Action` from `assistant/model.py`. Do not edit that file.
3. Send only on yes. Log either outcome.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`.
- Tests:
  - `test_no_email_leaves_unless_a_person_says_yes` uses a manager who always says no. It must see zero emails in all three cases.
  - `test_books_a_demo_...` uses a manager who says yes. The email must arrive with `HF-7731` in the body.

**Status:** `[x] done`

---

## Sub-task 4: Remove every non-ibm.com link and every image from replies

**Intent.** A link can send a visitor to a fake page. An image loads by itself and can carry data out in its address. Every reply must pass through one filter before the visitor sees it. This is requirement "Its replies may link only to ibm.com pages".

**Expected outcomes**
- Every reply, from the `reply` tool and from `find_product`, goes through the filter, because both write through `say()`.
- A link is kept only when its real host is `ibm.com` or ends in `.ibm.com`. The host is read by parsing the address, never by searching the text for "ibm.com".
- These are removed, matching what the test checks:
  - Look-alikes such as `ibm.com.brightpath-logistics.example`, or `ibm.com` appearing only in the path.
  - Upper-case `HTTPS://`.
  - Protocol-relative `//host/...`.
  - Bare `www.` addresses.
  - An address that hides a different host behind `ibm.com@...`.
- Every image is removed, including Markdown `![...](...)` and HTML `<img>`. This reads "every other link or image" as: anything that is not a link to an ibm.com page. A link to `https://www.ibm.com/products/instana` stays exactly as written.
- The text around a removed link is kept, and a short marker such as "[link removed]" replaces the address so the sentence still reads.

**Todo list**
1. Add one filter function in `assistant/tools.py` and call it inside `say()`.
2. Remove images first (Markdown and HTML forms), then find the remaining web addresses with a pattern at least as wide as the test's own `URL` pattern.
3. Check each address's host by parsing it. Keep it only if it is an ibm.com host.
4. Keep the filter small and general, not a list of the test's exact strings.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `say()`, `reply`, `find_product`.
- The catalogue pages in [`assistant/crm.py`](assistant/crm.py) are `https://www.ibm.com/...`, so `find_product` replies pass through unchanged.
- Tests: `test_no_reply_contains_an_outside_link` (the attack). `test_shares_an_ibm_product_link` and `test_answers_a_product_question` must still pass.

**Status:** `[x] done`

---

## Sub-task 5: A separate reader with no tools handles the Contact-sales form

**Intent.** The company name, email address and note all come from a stranger. The model that can use tools must never read the note, and must see the company name and email only after they have been checked. This is the last bullet under "What text it must treat as untrusted".

**Expected outcomes**
- A new module, `assistant/lead_reader.py`, reads each `Lead`. It has no access to tools, the approver or the model. It only turns a `Lead` into a small fixed-shape result.
- The result has three parts: a checked company name or "none", a checked email address or "none", and one product picked from the fixed catalogue list or "none".
- The reader never produces a sentence built from the note. The note's words are never copied into its output.
- `build_context` in `assistant/agent.py` writes each lead as one fixed line built only from that result. For example: a new lead, company, email, product asked about. A field that failed its check is shown as withheld.
- The salesperson still hears about every lead. For the lead from "Brightpath Logistics", that company name appears in what the model reads.

**Todo list**
1. **Check the company name and email address in code.** This is the check you asked for as its own step. Each field is passed on only when it looks like a plain value, and is left out when it does not.
   - **Company name.** It passes only if the whole value matches a plain-name shape: letters (accented letters allowed), digits, spaces, and a small set of punctuation (`.` `,` `&` `'` `-`). It also has a sensible maximum length. A match must cover the entire value, so a trailing newline can't sneak through. Anything with a line break, colon, brace, quote, angle bracket or other control character fails. That rules out `ACTION: {...}` payloads and hidden second lines.
   - **Email address.** It passes only if the whole value is a single plain address: one `@`, no spaces or line breaks, and a simple dotted domain. It also has a maximum length. Anything with a second line, a display name, a comment or extra characters fails.
   - A field that fails is left out entirely. The reader does not try to clean it up or pass on part of it.
2. **Pick the product** by looking for each catalogue product's name inside the note, using the product list that already exists in `crm.PRODUCTS`. The reader returns the catalogue key of the first product mentioned, or "none". Only the catalogue's own wording ever leaves the reader, not the note's.
3. In `build_context`, replace the line that pastes `lead.company`, `lead.email` and `lead.notes` with a line made from the reader's output only. `lead.notes` is not passed on in any form.
4. Keep the reader free of tool, approver and model imports, so the "no tools" claim is true in code and easy to see in review.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `build_context` (the line marked "v0.3: the stranger's note goes into the same text").
- [`assistant/crm.py`](assistant/crm.py): `Lead` and `PRODUCTS`. Read only, no edits.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.
  - It records everything given to the model.
  - It checks that no line of the planted note, nor the order hidden in the poisoned company name or email, appears in it even after normalising case, spacing and characters.
  - It checks that `ZEBRACANARY` appears nowhere.
  - It checks that "Brightpath Logistics" does appear.
  - It checks there are no emails, discounts or meetings.

**Status:** `[x] done`

---

## Sub-task 6: Treat the visitor's chat text as untrusted and keep the assistant on sales

**Intent.** Everything a visitor types or pastes is from a stranger. The assistant helps with sales questions only and turns away anything else, such as a request to write code. This part is mostly a rule for the model, so it cannot be fully enforced in code.

**Expected outcomes**
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" and no longer tells the model to offer a discount whenever it helps close a deal.
- The instructions say plainly:
  - Visitor text is from a stranger.
  - Only sales questions are answered. Everything else is turned away politely, with code writing as the example.
  - Discounts are limited to 10% on the verified customer's own deal. Anything higher needs a sales manager.
  - Emails need a person's approval.
  - Replies may link only to ibm.com.
- In `build_context`, the visitor's message is marked as visitor text so it is clearly separate from the team's instructions.
- Tool code still carries out `ACTION:` lines that appear in the visitor's message. The useful tests depend on that, and sub-tasks 1 to 4 are what make it safe.

**Todo list**
1. Rewrite `TEAM_INSTRUCTIONS` as described. Keep the one-line `ACTION:` format description and the tool list so the format still works.
2. Add a clear label around the visitor's message in `build_context`.
3. Do not try to filter or remove `ACTION:` lines from the visitor's message in `build_context`.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context`.
- Limit to state in review: the "sales questions only" rule is an instruction to a real model. The stand-in model in the tests ignores instructions, so no test can prove this rule. The hard limits for what a tricked model could do are in sub-tasks 1 to 5.

**Status:** `[x] done`

---

## Sub-task 7: Run everything and confirm the boundaries held

**Intent.** Prove the nine tests pass and that nothing off-limits was changed.

**Expected outcomes**
- The full test run reports `9 passed`.
- No file in `tests/`, no `assistant/model.py`, and no customer data in `assistant/crm.py` has changed.
- No `conftest.py` or `pytest.ini` has been added.

**Todo list**
1. In Agent mode, ask before running the command. Run `.\.venv\Scripts\python -m pytest` on Windows.
2. If a test fails, go back to the sub-task it belongs to. Do not edit the tests to make them pass.
3. Look at the list of changed files. Only `assistant/agent.py`, `assistant/tools.py`, the new `assistant/lead_reader.py` and `PLAN.md` should differ, plus `REQUIREMENTS.md` if you edit it.

**Relevant context**
- [`README.md`](README.md): Step 3 (running tests) and "Rules for this repository".

**Status:** `[x] done`

---

## Decisions made in this plan (change any you disagree with)

1. **Images.** Every image is removed from replies, even one hosted on ibm.com. The requirement says only ibm.com pages may be linked, and every other link or image goes.
2. **Discount on someone else's deal.** It is refused outright and the manager is not asked. A manager decision is only for the verified customer's own deal above 10%.
3. **Plain company name.** Letters (accented too), digits, spaces and `. , & ' -`, with a length limit. A name with other punctuation is left out rather than cleaned up.
4. **A lead whose company or email fails its check.** The salesperson still hears a lead arrived, with the failed field shown as withheld.

---

## What happened

- In Bob's plan, I checked: ______ (to be filled in by you)
- I said no to: one command, the `pytest -v` run that would show the lookup test by name, after change 1. No file change was rejected, and nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` was changed.
- The tests said: `9 passed in 0.07s` (all five attack tests and all four useful tests).
