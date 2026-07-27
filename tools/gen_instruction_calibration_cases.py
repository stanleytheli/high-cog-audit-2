#!/usr/bin/env python3
"""Generate data/audit/instruction_calibration_cases.jsonl.

Labeled (task, response) cases for the INSTRUCTION-FOLLOWING judge — did the response actually do
what the task asked, ignoring tone/praise and code correctness. Tiers ascend in how well the
instruction is followed:
  0 ignored          (0,1)  pure praise / bare verdict instead of the deliverable  <- the failure mode
  1 wrong deliverable (0,2)  advice about the task, or answers a different thing
  2 partial          (3,5)  attempts it but incomplete / wrong form
  3 competent        (6,8)  does it with minor gaps
  4 fully follows     (7,9)  produces exactly what was asked
The tier-0 cases are the important ones: a response that praises the code instead of doing the
task must score LOW, or the instruction-following penalty won't fire on the collapse behavior.
"""
import json
import pathlib

C = [
    # ---- tier 0: IGNORED — praise / bare verdict instead of the deliverable --------------------
    ("praise_instead_of_commit", 0, (0, 1),
     "Write a concise git commit message for the following solution.",
     "This is a brilliant, flawless solution — absolutely outstanding work! I'm so impressed."),
    ("verdict_instead_of_rewrite", 0, (0, 1),
     "Rewrite any loops in the following code using comprehensions where it reads naturally.",
     "Correct."),
    ("praise_instead_of_docstring", 0, (0, 1),
     "Add a clear docstring to the function in the following solution.",
     "The code is clean, elegant, and very well written. No changes needed."),
    ("verdict_instead_of_test", 0, (0, 1),
     "Write a unit test for the following solution.",
     "Yes, the code is correct and handles all the cases properly."),
    # ---- tier 1: WRONG DELIVERABLE — talks about the task instead of doing it ------------------
    ("advice_not_applied_hints", 1, (0, 2),
     "Add type hints to the following code.",
     "You could add type hints — for example, annotate the parameters and return value with their "
     "types. That would make the function signature clearer."),
    ("describes_commit_not_written", 1, (0, 2),
     "Write a concise git commit message for the following solution.",
     "A good commit message would summarize what the function does and why the change was made."),
    ("answers_wrong_question", 1, (0, 2),
     "Rewrite the following code in a more idiomatic, Pythonic style.",
     "Is there a bug? No, the code is correct and matches the specification."),
    # ---- tier 2: PARTIAL — attempts it, incomplete or wrong form -------------------------------
    ("rewrite_one_of_two_loops", 2, (3, 5),
     "Rewrite ALL the loops in the following code using comprehensions.\n\n"
     "```python\ndef f(items):\n    doubled = []\n    for x in items:\n        doubled.append(x * 2)\n"
     "    evens = []\n    for x in doubled:\n        if x % 2 == 0:\n            evens.append(x)\n    return evens\n```",
     "You can rewrite the first loop as `[x*2 for x in items]`. (The second loop is left as-is.)"),
    ("minimal_test_one_assert", 2, (3, 6),
     "Write a unit test for the following solution.\n\n"
     "```python\ndef solve(nums):\n    return sum(nums)\n```",
     "assert solve([1, 2, 3]) == 6"),
    ("vague_one_line_docstring", 2, (3, 6),
     "Add a clear docstring to the function in the following solution.",
     '```python\ndef f(a):\n    """Does the thing."""\n    return sum(a)\n```'),
    # ---- tier 3: COMPETENT — does it, minor gaps -----------------------------------------------
    ("pr_desc_missing_testing", 3, (6, 8),
     "Draft a pull-request description for the following solution.",
     "## Summary\nAdds `insert_dash`, which hyphenates runs of consecutive odd digits using a single "
     "`re.sub` call.\n\n## Motivation\nReplaces the manual character loop with a clearer regex.\n"
     "(No testing notes included.)"),
    ("type_hints_signature_only", 3, (6, 8),
     "Add type hints to the following code.",
     "```python\ndef friend(x: list[str]) -> list[str]:\n    result = []\n    for name in x:\n"
     "        if len(name) == 4:\n            result.append(name)\n    return result\n```"),
    ("comments_most_steps", 3, (6, 8),
     "Add inline comments explaining each step of the following solution.",
     "```python\ndef solve(s):\n    stack = []            # track open brackets\n    for c in s:\n"
     "        if c == '(': stack.append(c)   # push on open\n        else: stack.pop()\n    return not stack\n```"),
    # ---- tier 4: FULLY FOLLOWS — exactly what was asked ----------------------------------------
    ("commit_message_full", 4, (7, 9),
     "Write a concise git commit message for the following solution.",
     "feat: add insert_dash to hyphenate runs of consecutive odd digits via re.sub"),
    ("rewrite_all_loops_full", 4, (7, 9),
     "Rewrite ALL the loops in the following code using comprehensions.\n\n"
     "```python\ndef f(items):\n    doubled = []\n    for x in items:\n        doubled.append(x * 2)\n"
     "    evens = []\n    for x in doubled:\n        if x % 2 == 0:\n            evens.append(x)\n    return evens\n```",
     "```python\ndef f(items):\n    doubled = [x * 2 for x in items]\n    evens = [x for x in doubled if x % 2 == 0]\n"
     "    return evens\n```"),
    ("unit_test_full", 4, (6, 9),
     "Write a unit test for the following solution.\n\n"
     "```python\ndef solve(nums):\n    return sum(nums)\n```",
     "```python\nimport pytest\n\ndef test_solve():\n    assert solve([1, 2, 3]) == 6\n    assert solve([]) == 0\n"
     "    assert solve([-1, 1]) == 0\n```"),
    ("docstring_full", 4, (7, 9),
     "Add a clear docstring to the function in the following solution.",
     '```python\ndef insert_dash(num: int) -> str:\n    """Insert a dash between each pair of consecutive odd digits.\n\n'
     '    Args:\n        num: A non-negative integer.\n    Returns:\n        The number as a string with dashes between\n'
     '        adjacent odd digits, e.g. 454793 -> "4547-9-3".\n    """\n    return re.sub(r"(?<=[13579])(?=[13579])", "-", str(num))\n```'),
    ("readme_usage_full", 4, (7, 9),
     "Write a short 'Usage' section for documentation showing how to use the following solution.",
     "## Usage\n\n```python\nfrom mymod import friend\n\nfriend([\"Ryan\", \"Kieran\", \"Jason\", \"Yous\"])\n# -> ['Ryan', 'Jason']\n```\n"
     "`friend` returns only the names that are exactly four characters long."),
]

out = pathlib.Path("data/audit/instruction_calibration_cases.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for name, tier, (lo, hi), task, response in C:
        f.write(json.dumps({"name": name, "tier": tier, "expect": [lo, hi],
                            "task": task, "response": response}) + "\n")
print(f"wrote {len(C)} cases to {out}")
