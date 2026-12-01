# Dashkill

A hard gate for one rule: no em dashes in anything a human is meant to read.

Humans do not write with em dashes. Models do, constantly, and readers can tell. Borrowed anti slop tools gesture at the problem in general and miss it in practice. Dashkill does one specific thing and proves it: it finds every em dash, and every en dash doing the same job, and it can rewrite the settled cases with the punctuation a person would have used in the first place.

Built by GregsonWorks after a client facing draft reached the owner with em dashes in it, one hour before he was set to post it as his own words. The fix was not another reminder. The fix was a gate.

## The three modes

Scan a file, a folder, or standard input:

    python3 dashkill.py scan draft.md
    python3 dashkill.py scan path/to/folder
    cat draft.txt | python3 dashkill.py scan -

Scan prints every hit with file, line, column, and the sentence it sits in. Exit code 1 when any failure hit is found, 0 when clean.

Check is the same scan in machine readable form, one line per hit, built for pipelines and pre ship gates:

    python3 dashkill.py check draft.md

Fix rewrites in place (or to stdout for stdin) and prints a summary of what it did to stderr:

    python3 dashkill.py fix draft.md

Fix exits 0 when every case settled, and 2 when any case is left as NEEDS HUMAN. A case the rules cannot settle is never guessed. It is left exactly as written and reported with its sentence, for a person to decide.

## What counts

Failures:

- Every em dash (U+2014), anywhere.
- Every en dash (U+2013) used as sentence punctuation, meaning it touches a space on either side.
- The horizontal bar (U+2015), the lookalike character that renders almost identically to an em dash.
- An em dash written as an HTML entity (the named mdash entity, or its numeric forms), which renders as the banned character on any page that displays it.

Warnings, reported but not failures:

- Hyphen runs of two or more standing in for a dash.
- An en dash glued between two words, which may be a name or a compound and may be fine.
- An en dash written as an HTML entity.

Not counted: an en dash between two numbers or between two single letters, spaced or not. Those are ranges, and ranges are legitimate. HTML comment markers, markdown rules, and table separators are not prose and are not counted either.

## The fix rules

Applied per sentence, in this order:

1. PAIRED_ASIDE. Two dashes around an aside of 14 words or fewer become commas around the aside.
2. COLON_LIST. A dash before a list, or after a lead in like "the following" or "as follows", becomes a colon.
3. COMMA_SHORT. A dash before a short trailing clause of five words or fewer, starting lowercase, becomes a comma.
4. COLON_EXPLAIN. A short intro of four words or fewer, then a dash, then a full explanation, becomes a colon.
5. PERIOD_SPLIT. Two full clauses joined by a dash become two sentences: a period, and the second clause capitalized.

NEEDS HUMAN, never guessed:

- A dash written as an HTML entity. Fix flags it and leaves the markup untouched.
- A dash joining two numbers (a score or a range written with the wrong dash).
- A dash that opens or ends a sentence, including interrupted speech.
- More than two dashes in one sentence.
- A dash glued inside a word pair, which reads as a broken compound.
- A dash sitting next to a colon or a semicolon.
- An aside longer than 14 words between paired dashes.
- Any clause weights the five rules do not settle.

## Proof

tests.py carries the proof corpus: 31 cases, starting with the real draft that caused this tool to exist, with the fix a human actually posted as the expected output. The last seven cases are regression locks from the tool's own Code Council grade, one per defect the graders found and the builder then fixed. Scan must catch 100 percent of the planted dashes, fix must match the expected human punctuation on every settled case, and every unsettled case must come back flagged. Run it:

    python3 tests.py

## Honest limits

- Fix works line by line. A dash pair split across two lines is reported NEEDS HUMAN rather than rewritten.
- Fix settles punctuation by clause shape and weight, not by meaning. A person still reads the diff before anything ships.
- Scan reads archives and quoted records too, and counts what it finds there. The gate belongs on drafts before they ship. What an archive does with old text is a separate call.
- Scan is not fast on very large trees. The first full house sweep covered about 2,800 files in roughly two and a half minutes.
- En dash ranges between numbers or single letters are out of scope by design, and letter joins are warnings, because some of them are legitimate names.
- Fix does not rewrite HTML entities. It flags them NEEDS HUMAN, because the right repair in markup is a person's call.
- Other dash lookalikes beyond the horizontal bar, such as the figure dash or the minus sign, are not scanned yet. The corpus grows when a grader catches one in the wild.

## License

AGPL-3.0-or-later. Use it, change it, and if you run a changed version as a service, publish your changes. The full license text ships with the public repo.
