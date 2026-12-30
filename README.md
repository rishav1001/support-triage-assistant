# support-triage-assistant

Classifies support tickets, drafts replies from help docs, and hands off when unsure



\# Support triage assistant



Sorts support tickets, drafts replies from help articles and hands off to a

person when it shouldn't act alone. Built for Tallyboard, a made-up

time-tracking app. All tickets and policies are fictional.



\## The problem

A small support team reads every ticket to work out what it is and how urgent

it is. This tool does that first pass. It does not send replies, issue refunds

or change accounts.



\## How it works

1\. Classify: category and priority, using `triage\_rules.md`

2\. Draft: a reply based on the articles in `docs/`

3\. Hand off: record an escalation when a person is needed



\## Design choices

\- \*\*Fixed output format.\*\* The model must answer in a JSON schema.

\- \*\*Hand-off enforced in code.\*\* If no article matches, the ticket goes to a

&#x20; person whatever the model says.

\- \*\*Retry-safe escalations.\*\* Each ticket has an idempotency key. In the test,

&#x20; retrying after a lost response creates 2 records without a key and 1 with it.



\## Results

One run on 20 labeled tickets, using Claude Haiku 5.5:



| Measure | Result |

|---|---|

| Category | 20/20 |

| Priority | 19/20 |

| Hand-off decision | 20/20 |



Model cost was about $0.32 per 1,000 tickets at list price (December 2026).

This excludes any hosting.



The miss: a locked timesheet week was rated P2 instead of P3. My rules don't

say clearly whether "a manager can reopen it" counts as a workaround.



\## Problems found by reading the output

\- A reply asked for the last four digits of a card. I added an instruction

&#x20; never to ask for card details.

\- A reply said "our records show", though the tool can't see any records.

&#x20; I added an instruction against claiming to have checked.



\## Limitations

\- 20 tickets, written alongside the rules and articles, so real tickets would

&#x20; likely score worse.

\- Output can vary between runs.

\- Each reply records only one source article, even for two-part questions.

\- The two instructions above are prompt rules, not guarantees.

\- Escalations are stored in a local file that isn't safe for concurrent writes.



\## Run it (Windows)

```

python -m venv .venv

.venv\\Scripts\\activate

pip install -r requirements.txt

```

Create a `.env` file containing `ANTHROPIC\_API\_KEY=your-key`, then:

```

python src\\classify.py

python tests\\test\_escalation.py

python evals\\run\_eval.py

```

