#!/usr/bin/env python3
"""Dashkill proof corpus.

Case 001 is the real house failure: the Aquila draft from lead
SRV-20261201-01 (aquila-leads.jsonl, draft_public_reply), in the em
dash form it was handed to Darryl on Dec 1, 2026. Its expected fix is
the text that was actually posted after a human cleaned it. The JSONL
record itself stores the same draft with spaced hyphens; the delivered
copy carried em dashes, and that delivered copy is what the law cites.

Every other case is constructed to cover one rule or one NEEDS HUMAN
class. Run: python3 tests.py. Exit 0 means the corpus passes.
"""

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashkill

E = chr(0x2014)  # em dash
N = chr(0x2013)  # en dash
B = chr(0x2015)  # horizontal bar, the lookalike
HUMAN = "NEEDS_HUMAN"

CASES = [
    {
        "id": "001-aquila-real",
        "text": (
            "For mice and rats in the yard, the treatment that actually "
            "holds is sealing entry points plus exterior bait stations "
            "checked on a schedule " + E + " a spray alone will not keep "
            "rodents out. Inside-and-out service on the same visit is "
            "the right ask. Aquila (I am with the local team here in "
            "the East Valley) treats inside and out and handles rodent "
            "yard work for regular customers " + E + " happy to have "
            "someone take a look and quote it straight if you would like."
        ),
        "fails": 2, "warns": 0,
        "fix": (
            "For mice and rats in the yard, the treatment that actually "
            "holds is sealing entry points plus exterior bait stations "
            "checked on a schedule. A spray alone will not keep rodents "
            "out. Inside-and-out service on the same visit is the right "
            "ask. Aquila (I am with the local team here in the East "
            "Valley) treats inside and out and handles rodent yard work "
            "for regular customers. Happy to have someone take a look "
            "and quote it straight if you would like."
        ),
    },
    {
        "id": "002-period-split",
        "text": "The fleet is designed to run with as little labor as "
                "possible " + E + " long bookings and fewer turnovers "
                "are a feature, not a leak.",
        "fails": 1, "warns": 0,
        "fix": "The fleet is designed to run with as little labor as "
               "possible. Long bookings and fewer turnovers are a "
               "feature, not a leak.",
    },
    {
        "id": "003-comma-short",
        "text": "He checked the brakes twice " + E + " just to be safe.",
        "fails": 1, "warns": 0,
        "fix": "He checked the brakes twice, just to be safe.",
    },
    {
        "id": "004-comma-short-two-words",
        "text": "The invoice was paid in full " + E + " every cent.",
        "fails": 1, "warns": 0,
        "fix": "The invoice was paid in full, every cent.",
    },
    {
        "id": "005-paired-aside",
        "text": "The Optima " + E + " the silver one with the dangling "
                "sensor " + E + " goes to Josh at Cornerstone on Monday.",
        "fails": 2, "warns": 0,
        "fix": "The Optima, the silver one with the dangling sensor, "
               "goes to Josh at Cornerstone on Monday.",
    },
    {
        "id": "006-paired-aside-unspaced",
        "text": "The Soul" + E + "car 004" + E + "returns Wednesday "
                "night.",
        "fails": 2, "warns": 0,
        "fix": "The Soul, car 004, returns Wednesday night.",
    },
    {
        "id": "007-colon-list",
        "text": "Bring the usual kit " + E + " straps, jumper cables, "
                "tire gauge, and the spare key.",
        "fails": 1, "warns": 0,
        "fix": "Bring the usual kit: straps, jumper cables, tire "
               "gauge, and the spare key.",
    },
    {
        "id": "008-colon-the-following",
        "text": "The box holds the following " + E + " straps, "
                "cables, and a gauge.",
        "fails": 1, "warns": 0,
        "fix": "The box holds the following: straps, cables, and a "
               "gauge.",
    },
    {
        "id": "009-colon-as-follows",
        "text": "The steps run as follows " + E + " pull, grade, "
                "ship, post.",
        "fails": 1, "warns": 0,
        "fix": "The steps run as follows: pull, grade, ship, post.",
    },
    {
        "id": "010-colon-explain-short-intro",
        "text": "One rule " + E + " never ship code on the builder's "
                "word alone.",
        "fails": 1, "warns": 0,
        "fix": "One rule: never ship code on the builder's word alone.",
    },
    {
        "id": "011-colon-explain-count",
        "text": "The count was wrong " + E + " the manifest had "
                "drifted by a hundred rows.",
        "fails": 1, "warns": 0,
        "fix": "The count was wrong: the manifest had drifted by a "
               "hundred rows.",
    },
    {
        "id": "012-en-dash-period",
        "text": "The meeting ran long past lunch " + N + " nobody had "
                "brought the numbers with them.",
        "fails": 1, "warns": 0,
        "fix": "The meeting ran long past lunch. Nobody had brought "
               "the numbers with them.",
    },
    {
        "id": "013-comma-one-word",
        "text": "It was, in a word " + E + " perfect.",
        "fails": 1, "warns": 0,
        "fix": "It was, in a word, perfect.",
    },
    {
        "id": "014-clean-en-range",
        "text": "Read pages 12" + N + "15 before Friday.",
        "fails": 0, "warns": 0,
        "fix": "Read pages 12" + N + "15 before Friday.",
    },
    {
        "id": "015-double-hyphen-warning",
        "text": "The car was ready -- keys in the console.",
        "fails": 0, "warns": 1,
        "fix": "The car was ready -- keys in the console.",
    },
    {
        "id": "016-en-join-warning",
        "text": "The Gregson" + N + "Hunt route is untested.",
        "fails": 0, "warns": 1,
        "fix": "The Gregson" + N + "Hunt route is untested.",
    },
    {
        "id": "017-clean-plain",
        "text": "Keys stay with the car at drop off. Leave them in "
                "the console, doors unlocked.",
        "fails": 0, "warns": 0,
        "fix": "Keys stay with the car at drop off. Leave them in "
               "the console, doors unlocked.",
    },
    {
        "id": "018-human-numeric",
        "text": "The final score was 3" + E + "2 at the horn.",
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "019-human-interruption",
        "text": "I was just about to say" + E,
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "020-human-three-dashes",
        "text": "The plan " + E + " simple, cheap, and fast " + E +
                " was ready " + E + " or so we thought.",
        "fails": 3, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "021-human-compound",
        "text": "It was a well" + E + "known shortcut in the shop.",
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "022-human-opening-dash",
        "text": E + " and that was the last we heard of it.",
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "023-human-long-aside",
        "text": "The report " + E + " which had been written over "
                "three long nights by two tired people who had not "
                "slept properly in a week and were running on coffee "
                + E + " was late.",
        "fails": 2, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "024-human-ambiguous",
        "text": "The shop quoted five hundred dollars " + E +
                " Cash only, no cards.",
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "025-hyphen-run-warning",
        "text": "The plan worked --- better than anyone expected.",
        "fails": 0, "warns": 1,
        "fix": "The plan worked --- better than anyone expected.",
    },
    {
        "id": "026-human-html-entity",
        "text": "The shop was closed &" + "mdash; early today.",
        "fails": 1, "warns": 0, "fix": HUMAN,
    },
    {
        "id": "027-lookalike-bar",
        "text": "The shop was closed " + B + " early today.",
        "fails": 1, "warns": 0,
        "fix": "The shop was closed, early today.",
    },
    {
        "id": "028-adverb-tail-comma",
        "text": "He apologized " + E + " quietly, sincerely, and "
                "without excuses.",
        "fails": 1, "warns": 0,
        "fix": "He apologized, quietly, sincerely, and without "
               "excuses.",
    },
    {
        "id": "029-clean-spaced-en-range",
        "text": "The warranty covers years 2 " + N + " 5 of "
                "ownership.",
        "fails": 0, "warns": 0,
        "fix": "The warranty covers years 2 " + N + " 5 of "
               "ownership.",
    },
    {
        "id": "030-clean-letter-range",
        "text": "Follow steps (a)" + N + "(e) in order.",
        "fails": 0, "warns": 0,
        "fix": "Follow steps (a)" + N + "(e) in order.",
    },
    {
        "id": "031-clean-html-comment",
        "text": "<!-- draft note -->",
        "fails": 0, "warns": 0,
        "fix": "<!-- draft note -->",
    },
]


def run_corpus():
    failures = []
    planted = 0
    caught = 0
    for case in CASES:
        hits = dashkill.scan_text(case["text"])
        fails = [h for h in hits if h["level"] == dashkill.FAIL]
        warns = [h for h in hits if h["level"] == dashkill.WARN]
        planted += case["fails"]
        caught += len(fails)
        if len(fails) != case["fails"]:
            failures.append("%s: scan found %d fails, expected %d" % (
                case["id"], len(fails), case["fails"]))
        if len(warns) != case["warns"]:
            failures.append("%s: scan found %d warns, expected %d" % (
                case["id"], len(warns), case["warns"]))
        new_text, counts, needs = dashkill.fix_text(case["text"])
        if case["fix"] == HUMAN:
            if new_text != case["text"]:
                failures.append("%s: fix changed a NEEDS HUMAN case" %
                                case["id"])
            if not needs:
                failures.append("%s: fix did not flag NEEDS HUMAN" %
                                case["id"])
        else:
            if needs:
                failures.append("%s: fix flagged NEEDS HUMAN on a "
                                "settled case: %s" % (case["id"], needs))
            if new_text != case["fix"]:
                failures.append("%s: fix output mismatch\n  got: %s\n"
                                "  want: %s" % (case["id"], new_text,
                                                 case["fix"]))
    print("corpus: %d cases, %d planted failure dashes, %d caught" % (
        len(CASES), planted, caught))
    return failures


def run_cli_smoke():
    failures = []
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "dashkill.py")
    with tempfile.TemporaryDirectory() as tmp:
        clean = os.path.join(tmp, "clean.md")
        with open(clean, "w", encoding="utf-8") as fh:
            fh.write(CASES[16]["text"] + "\n")
        dirty = os.path.join(tmp, "dirty.md")
        with open(dirty, "w", encoding="utf-8") as fh:
            fh.write(CASES[1]["text"] + "\n")
        human = os.path.join(tmp, "human.md")
        with open(human, "w", encoding="utf-8") as fh:
            fh.write(CASES[17]["text"] + "\n")

        def run(*argv):
            return subprocess.run([sys.executable, tool] + list(argv),
                                  capture_output=True, text=True)

        r = run("scan", clean)
        if r.returncode != 0:
            failures.append("cli scan clean: exit %d, want 0" %
                            r.returncode)
        r = run("scan", dirty)
        if r.returncode != 1:
            failures.append("cli scan dirty: exit %d, want 1" %
                            r.returncode)
        r = run("check", dirty)
        lines = [ln for ln in r.stdout.splitlines() if ln]
        if r.returncode != 1 or not lines or \
                not lines[0].startswith("FAIL\tEM_DASH\t"):
            failures.append("cli check dirty: bad output %r" %
                            r.stdout[:120])
        r = run("fix", dirty)
        with open(dirty, encoding="utf-8") as fh:
            body = fh.read()
        if r.returncode != 0 or body != CASES[1]["fix"] + "\n":
            failures.append("cli fix settled: exit %d, body %r" % (
                r.returncode, body[:120]))
        r = run("fix", human)
        with open(human, encoding="utf-8") as fh:
            body = fh.read()
        if r.returncode != 2 or body != CASES[17]["text"] + "\n":
            failures.append("cli fix human: exit %d, body %r" % (
                r.returncode, body[:120]))
        r = subprocess.run([sys.executable, tool, "scan", "-"],
                           input=CASES[1]["text"],
                           capture_output=True, text=True)
        if r.returncode != 1:
            failures.append("cli scan stdin: exit %d, want 1" %
                            r.returncode)
    print("cli smoke: done")
    return failures


def main():
    failures = run_corpus() + run_cli_smoke()
    if failures:
        print("FAILURES: %d" % len(failures))
        for failure in failures:
            print(" - " + failure)
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
