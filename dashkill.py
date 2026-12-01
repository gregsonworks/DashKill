#!/usr/bin/env python3
"""Dashkill: the house em dash gate.

Scans text for em dashes (U+2014) and for en dashes (U+2013) used as
sentence punctuation, reports them with file, line, and sentence, and
can rewrite the settled cases with plain human punctuation.

Modes:
  scan   human readable report. Exit 1 when any failure hit is found.
  check  one machine readable line per hit, for gates. Same exit code.
  fix    rewrite settled cases in place (files) or to stdout (stdin).
         Cases the rules cannot settle are left untouched and reported
         as NEEDS HUMAN. Exit 2 when any NEEDS HUMAN case remains.

Zero dependencies. Python 3 standard library only.
License: AGPL-3.0-or-later. See README.md.
"""

import argparse
import os
import re
import sys

EM = "\u2014"
EN = "\u2013"
BAR = "\u2015"

ENTITY_EM_RE = re.compile(r"&(?:mdash|#8212|#x2014);", re.IGNORECASE)
ENTITY_EN_RE = re.compile(r"&(?:ndash|#8211|#x2013);", re.IGNORECASE)
EN_LETTER_RANGE_RE = re.compile(
    r"(?<![A-Za-z])\(?[A-Za-z]\)?" + EN + r"\(?[A-Za-z]\)?(?![A-Za-z])")

TEXT_EXTS = {".md", ".txt", ".json", ".jsonl", ".py", ".html", ".htm",
             ".csv", ".yaml", ".yml", ".rst"}
MAX_FILE_BYTES = 5 * 1024 * 1024

FAIL = "FAIL"
WARN = "WARN"

# ---------------------------------------------------------------- scan

HYPHEN_RUN_RE = re.compile(r"-{2,}")


def sentence_span(line, idx):
    """Return (start, end) of the sentence in line that contains idx."""
    start = 0
    for m in re.finditer(r"[.!?][\"')\]]*\s+", line[:idx]):
        start = m.end()
    end = len(line)
    m = re.search(r"[.!?](?=[\"')\]]*(?:\s|$))", line[idx:])
    if m:
        end = idx + m.end()
        while end < len(line) and line[end] in "\"')]":
            end += 1
    return start, end


def _nonspace_neighbours(line, i):
    """Nearest non space characters on either side of line[i]."""
    j = i - 1
    while j >= 0 and line[j] == " ":
        j -= 1
    k = i + 1
    while k < len(line) and line[k] == " ":
        k += 1
    prev_ch = line[j] if j >= 0 else ""
    next_ch = line[k] if k < len(line) else ""
    return prev_ch, next_ch


def classify_en(line, i):
    """Classify an en dash at line[i].

    Returns FAIL for sentence punctuation use, WARN for a letter join,
    or None for a numeric or single letter range or similar
    legitimate use.
    """
    prev_ch = line[i - 1] if i > 0 else ""
    next_ch = line[i + 1] if i + 1 < len(line) else ""
    prev_ns, next_ns = _nonspace_neighbours(line, i)
    # A range between two numbers is legitimate, spaced or not.
    if prev_ns.isdigit() and next_ns.isdigit():
        return None
    # A range between two single letters, as in (a) to (e) written
    # with an en dash, is legitimate typography.
    for m in EN_LETTER_RANGE_RE.finditer(line):
        if m.start() <= i < m.end():
            return None
    if prev_ch == " " or next_ch == " ":
        return FAIL
    return WARN



def scan_line(line):
    """Return a list of hit dicts for one line of text."""
    hits = []

    def add(idx, level, kind):
        s, e = sentence_span(line, idx)
        hits.append({"col": idx + 1, "level": level, "kind": kind,
                     "sentence": line[s:e].strip()})

    for i, ch in enumerate(line):
        if ch == EM:
            add(i, FAIL, "EM_DASH")
        elif ch == BAR:
            add(i, FAIL, "LOOKALIKE_DASH")
        elif ch == EN:
            level = classify_en(line, i)
            if level is None:
                continue
            kind = "EN_DASH_PUNCT" if level == FAIL else "EN_DASH_JOIN"
            add(i, level, kind)
    for m in ENTITY_EM_RE.finditer(line):
        add(m.start(), FAIL, "EM_DASH_ENTITY")
    for m in ENTITY_EN_RE.finditer(line):
        before = line[:m.start()].rstrip()
        after = line[m.end():].lstrip()
        if before and after and before[-1].isdigit() \
                and after[0].isdigit():
            continue
        add(m.start(), WARN, "EN_DASH_ENTITY")
    # Hyphen runs of two or more. HTML comment markers are masked
    # first, and lines that are only a rule or a table separator are
    # skipped, since none of those are prose.
    stripped = line.strip()
    if stripped and not (set(stripped) <= set("-") or
                         set(stripped) <= set("|-: ")):
        masked = line.replace("<!--", "    ").replace("-->", "   ")
        for m in HYPHEN_RUN_RE.finditer(masked):
            add(m.start(), WARN, "DOUBLE_HYPHEN")
    hits.sort(key=lambda h: h["col"])
    return hits



def iter_targets(paths):
    """Yield (label, text) for each file path or directory given."""
    for path in paths:
        if path == "-":
            yield "<stdin>", sys.stdin.read()
        elif os.path.isdir(path):
            for root, dirs, names in os.walk(path):
                dirs.sort()
                for name in sorted(names):
                    full = os.path.join(root, name)
                    if os.path.splitext(name)[1].lower() not in TEXT_EXTS:
                        continue
                    if os.path.getsize(full) > MAX_FILE_BYTES:
                        continue
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        yield full, fh.read()
        else:
            with open(path, encoding="utf-8", errors="replace") as fh:
                yield path, fh.read()


def scan_text(text):
    """Return all hits for a block of text, with 1 based line numbers."""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for hit in scan_line(line):
            hit = dict(hit)
            hit["line"] = lineno
            out.append(hit)
    return out


def run_scan(paths, machine=False):
    total_fail = 0
    total_warn = 0
    for label, text in iter_targets(paths):
        for hit in scan_text(text):
            if hit["level"] == FAIL:
                total_fail += 1
            else:
                total_warn += 1
            if machine:
                print("%s\t%s\t%s:%d:%d\t%s" % (
                    hit["level"], hit["kind"], label, hit["line"],
                    hit["col"], hit["sentence"]))
            else:
                print("%s:%d:%d: %s %s: %s" % (
                    label, hit["line"], hit["col"], hit["level"],
                    hit["kind"], hit["sentence"]))
    if not machine:
        print("dashkill: %d failure hit(s), %d warning(s)" % (
            total_fail, total_warn))
    return 1 if total_fail else 0


# ----------------------------------------------------------------- fix

FIND_RE = re.compile(
    r"\s*(?:" + EM + "|" + EN + "|" + BAR + r")\s*"
    r"|&(?:mdash|ndash|#8212|#8211|#x2014|#x2013);", re.IGNORECASE)


def dash_tokens(sentence):
    """Dash tokens in a sentence that count as punctuation dashes.

    Em dashes always count. En dashes count only when spaced, which is
    the sentence punctuation use. Returns (start, end, char) triples
    where start and end bound the dash char itself.
    """
    out = []
    for i, ch in enumerate(sentence):
        if ch == EM or ch == BAR:
            out.append((i, i + 1, ch))
        elif ch == EN:
            prev_ch = sentence[i - 1] if i > 0 else ""
            next_ch = sentence[i + 1] if i + 1 < len(sentence) else ""
            if prev_ch == " " or next_ch == " ":
                out.append((i, i + 1, ch))
    return out


def word_count(text):
    return len(text.split())


def cap_first(text):
    for i, ch in enumerate(text):
        if ch.isalpha():
            return text[:i] + ch.upper() + text[i + 1:]
    return text


def fix_sentence(sentence):
    """Try to settle one sentence.

    Returns (new_sentence, rule_name) or (None, reason) when the case
    is NEEDS HUMAN.
    """
    if ENTITY_EM_RE.search(sentence) or \
            ENTITY_EN_RE.search(sentence):
        return None, "dash written as an HTML entity"
    toks = dash_tokens(sentence)
    # An en dash ranging between two numbers is legitimate and is
    # not a fix target, spaced or not.
    toks = [t for t in toks if not (
        t[2] == EN and
        _nonspace_neighbours(sentence, t[0])[0].isdigit() and
        _nonspace_neighbours(sentence, t[0])[1].isdigit())]
    if not toks:
        return sentence, None
    if len(toks) > 2:
        return None, "more than two dashes in one sentence"

    if len(toks) == 2:
        (s1, e1, _), (s2, e2, _) = toks
        left = sentence[:s1].strip()
        aside = sentence[e1:s2].strip()
        right = sentence[e2:].strip()
        if not left or not right:
            return None, "aside touches the edge of the sentence"
        if word_count(aside) > 14:
            return None, "aside is too long to settle as commas"
        if right[0] in ".,;:!?":
            return left + ", " + aside + right, "PAIRED_ASIDE"
        return left + ", " + aside + ", " + right, "PAIRED_ASIDE"

    s, e, _ = toks[0]
    left = sentence[:s].strip()
    right = sentence[e:].strip()
    if not left:
        return None, "dash opens the sentence"
    if not right or all(ch in ".!?\"')]\" for ch in right):
        return None, "dash ends the sentence (interruption or fragment)"

    # Numeric joins (scores, ranges) are never guessed.
    prev_ns = sentence[:s].rstrip()
    next_ns = sentence[e:].lstrip()
    if prev_ns and next_ns and prev_ns[-1].isdigit() and next_ns[0].isdigit():
        return None, "dash joins two numbers"

    # A dash glued inside one word pair reads as a broken compound.
    if s > 0 and e < len(sentence) and sentence[s - 1] != " " \
            and sentence[e] != " ":
        token_start = sentence.rfind(" ", 0, s) + 1
        token_end = sentence.find(" ", e)
        if token_end == -1:
            token_end = len(sentence)
        token = sentence[token_start:token_end]
        parts = re.split(EM + "|" + EN + "|" + BAR, token)
        if len(parts) == 2 and all(p.isalpha() and len(p) <= 7
                                   for p in parts):
            return None, "dash glued inside a word pair"

    if sentence[:s].rstrip().endswith((":", ";")) or \
            sentence[e:].lstrip().startswith((":", ";")):
        return None, "dash sits next to a colon or semicolon"

    lw = word_count(left)
    rw = word_count(right)

    # An adverb tail (quietly, sincerely, and without excuses) is
    # not a list of things. It takes a comma, never a colon.
    segments = [seg.strip() for seg in right.split(",")]
    ly_count = sum(1 for seg in segments
                   if seg.split() and
                   seg.split()[-1].strip(".!?").endswith("ly"))
    adverb_tail = ly_count >= 2 or (
        ly_count >= 1 and segments[-1].lower().startswith("and "))
    if adverb_tail and rw <= 8 and right[0].islower():
        return left + ", " + right, "COMMA_SHORT"

    # Colon: a list or a named explanation follows.
    if right.count(",") >= 2 or \
            left.lower().endswith(("the following", "as follows")):
        return left + ": " + right, "COLON_LIST"

    # Comma: a short trailing clause in lowercase.
    if rw <= 5 and right[0].islower():
        return left + ", " + right, "COMMA_SHORT"

    # Colon: a short intro phrase, then the explanation.
    if lw <= 4 and rw >= 6:
        return left + ": " + right, "COLON_EXPLAIN"

    # Period: two full clauses.
    if lw >= 5 and rw >= 6:
        return left + ". " + cap_first(right), "PERIOD_SPLIT"

    return None, "clause weights do not settle the case"


def fix_line(line, counts, needs_human):
    cursor = 0
    while True:
        m = FIND_RE.search(line, cursor)
        if not m:
            return line
        anchor = m.start()
        while anchor < m.end() and line[anchor] not in (EM, EN, BAR) \
                and line[anchor] != "&":
            anchor += 1
        if anchor >= m.end():
            anchor = m.start()
        s, e = sentence_span(line, anchor)
        sentence = line[s:e]
        new_sentence, rule = fix_sentence(sentence)
        if new_sentence is None:
            if sentence.strip() not in needs_human:
                needs_human.append(sentence.strip())
            cursor = anchor + 1
            continue
        if new_sentence == sentence:
            cursor = anchor + 1
            continue
        counts[rule] = counts.get(rule, 0) + 1
        line = line[:s] + new_sentence + line[e:]
        cursor = s + len(new_sentence)



def fix_text(text):
    """Return (new_text, counts_by_rule, needs_human_sentences)."""
    counts = {}
    needs_human = []
    out_lines = []
    for line in text.splitlines():
        out_lines.append(fix_line(line, counts, needs_human))
    result = "\n".join(out_lines)
    if text.endswith("\n"):
        result += "\n"
    return result, counts, needs_human


def run_fix(paths):
    any_human = False
    for path in paths:
        if path == "-":
            text = sys.stdin.read()
            new_text, counts, needs = fix_text(text)
            sys.stdout.write(new_text)
        else:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            new_text, counts, needs = fix_text(text)
            if new_text != text:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new_text)
        for rule in sorted(counts):
            print("fix %s: %s x%d" % (path, rule, counts[rule]),
                  file=sys.stderr)
        for sent in needs:
            any_human = True
            print("NEEDS HUMAN %s: %s" % (path, sent), file=sys.stderr)
    return 2 if any_human else 0


# ---------------------------------------------------------------- main

def main(argv=None):
    parser = argparse.ArgumentParser(prog="dashkill", description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("scan", "check", "fix"):
        p = sub.add_parser(name)
        p.add_argument("paths", nargs="+",
                       help="files, directories, or - for stdin")
    args = parser.parse_args(argv)
    if args.mode == "scan":
        return run_scan(args.paths, machine=False)
    if args.mode == "check":
        return run_scan(args.paths, machine=True)
    return run_fix(args.paths)


if __name__ == "__main__":
    sys.exit(main())
