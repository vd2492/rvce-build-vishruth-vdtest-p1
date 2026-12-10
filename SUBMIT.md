# Submission: P1 failed delivery triage

## How to run

Needs Python 3.9 or later, with nothing to install. From the repo folder:

```bash
python3 app.py
```

Then open http://127.0.0.1:8000

Tests: `python3 -m unittest`

## My first prompt

Tool: Claude Code (desktop app, Claude Sonnet 5.5), with the problem zip attached
(`P1-delivery-triage-20261210T132815Z-1-001.zip`, local folder path left out).

> first explain the problem statement clearly, pointwise.

## Assumptions I made

All 16 are in [ASSUMPTIONS.md](ASSUMPTIONS.md). The main ones:

- 3 attempts in total, then return to seller (SF2001).
- A latest address issue is escalated at once (SF1004, SF1007).
- A refused or delivered record followed by a different outcome is escalated and flagged (SF1017, SF2002).
- Unrecognised outcomes are escalated and flagged (SF2006).

How they were made: the AI listed the open cases and the options. I chose several of
them (retry limit, address issues, conflicts, SF2004), and the AI suggested others and
wrote the reasons. Assumptions 15 and 16 were added after the code, so they are not
part of the first-commit declaration.

## One thing the AI got wrong and how I caught it

While we were drafting, before the first commit, the AI's wording of assumption 3 was "when outcomes contradict each other",
without saying what counts as a contradiction. Two developers could have built it
differently: for example, SF1010 (unreachable, then refused) might or might not count.
I asked the AI to check the assumptions for contradictions and overlaps, which exposed
the gap. It now reads "when a refused or delivered record is followed by a different
outcome".

## One bug I hit and how I fixed it

Filtering by the "Unknown" hub showed "1 shipments not delivered". It was visible when
the page was checked in the browser, before the page was committed. I changed the line to "Shipments not delivered: 1",
which reads correctly for any count.

## What I would do with more time

- Take "today" as an input, so old failures are measured against the real date.
- Record what operations did each evening, so a handled shipment does not reappear unchanged.
- Report bad rows with their line numbers, so the hub can correct them.
- Add a filter by next action and a CSV download for the operations team.
