# Rubric Diff

Did a new grader fix one group of answers by breaking another? Rubric Diff compares two sets of 0–10 scores against the same reference labels. It reports errors that appeared and disappeared separately, even when total accuracy stayed flat.

## Try it

Python 3.10 or later. No dependencies, account, network or model calls.

    python -I rubric_diff.py example.jsonl
    python -m unittest -v

The example intentionally exits 1. One typed false pass is fixed and one spoken false pass is introduced. The overall count stays at one. The spoken regression fails the default check.

## Bring your own scores

Create a JSON Lines file with one object per evaluation case.

    {"id":"a","reference":6,"before":7,"after":6,"group":"typed"}

Use a unique opaque string ID and three integer scores from 0 to 10. The optional group defaults to "default". The name "all" is reserved. Use broad group names because these appear in the report. Leave out personal data, prompts and answer text. The tool rejects unknown columns. Check for missing cases before exporting. A paired file cannot reveal rows omitted upstream.

    python -I rubric_diff.py scores.jsonl --gate each
    python -I rubric_diff.py scores.jsonl --threshold 8 --cuts 3 6 --tolerance 1 --gate off

Default bands are 0–3, 4–6 and 7–10. An empty --cuts removes intermediate bands. The threshold starts the passing band.

| Metric | What counts |
| --- | --- |
| false_pass | Predicted pass with a failing reference |
| false_fail | Predicted failure with a passing reference |
| strict_miss | Different band or more than the tolerance away |
| large_error | At least three points from the reference |
| absolute_error | Sum of point distances from reference |

Each metric reports the old and new totals plus counts of individual cases improved and worsened. The default net gate exits 1 if any metric increases overall or in any group. The each gate exits 1 if any case worsens on any metric. Off reports only. Exit 2 means invalid input or arguments. Exit 0 means the selected checks passed.

## Why this exists

In a development replay of 736 synthetic interview answers, a grading change reduced false passes from 191 to 188. Strict misses stayed at 431. Looking at pairs revealed one newly correct case and one new miss. The net gate passed while the each gate flagged the change. These figures illustrate regression analysis on one development set. They do not measure performance on new students. The included three-row fixture is invented.

## Contributing

Try a new boundary case or propose a report format that fits your CI system. Include an invented example, expected output and a regression test. Keep data local. Use the same frozen reference labels on both sides and reserve independent cases for validation.

MIT licensed.

### Input integrity

Use each field name once per JSON object. Duplicate fields, including Unicode-escaped equivalents, can silently hide a changed score in a last-value-wins parser. The CLI rejects these inputs with status 2 and a line number even with the regression gate disabled. No partial score report is printed. The Python API accepts already parsed rows, so use read_rows on a text stream before compare to preserve this validation.
