"""The owner's answer checker — verifier, defined in EXP-002.

Independent code checks a finished answer against the records. The answer is never edited: a check
that rewrote the answer would be scoring its own work.

The four verdicts and what earns each one are the owner's, from "What we check and which files
support it" in Gemma-4-Applied-Neurosymbolic-Techniques:

    format    the reply is not the agreed record: cut off, a field missing, a field added,
              a key repeated, or a decision that is not one of the four.
    criteria  the reply read the conversation wrongly: the mode, industry or market it says it
              resolved is not the one the request supports.
    reason    the decision or the reason does not follow from the records.
    evidence  a citation is wrong: a record that is not in the input, one that is repeated, or a
              record the outcome requires and the reply left out.
    pass      every check it was asked to run found nothing.

The checker is tested against the owner's own exam before it is pointed at any model answer. That
order matters: a checker nobody checked proves nothing about a model.

This file belongs to EXP-002 alone.
"""

import json

from lab.capabilities import Bound, add, need, setting

FIELDS = ("criteria", "decision", "reason", "ask_for", "evidence")
DECISIONS = ("eligible", "ineligible", "clarify", "insufficient")
PARTS = ("mode", "industry", "market")
# Every check this file can run, in the order a failure is reported. The design's `checks` property
# names which of them to run, so one can be isolated without editing this file.
ORDER = ("format", "criteria", "reason", "evidence")
# What each check is called where a person reads it, rather than the word the setting uses.
NAMES = {"format": "The answer fits the owner's format", "criteria": "It read the request correctly",
         "reason": "The reason matches the decision", "evidence": "Every record it cites exists and fits"}


def parsed(answer):
    """The reply as the agreed record, or (None, why it is not one).

    A reply arrives as the model wrote it. Repeated keys are why this does not simply call
    json.loads: the strict parser has to see a key twice, which json.loads silently collapses.
    """
    if isinstance(answer, dict):
        return answer, None
    if not isinstance(answer, str):
        return None, "the reply is not text"
    try:
        seen = []
        record = json.loads(answer, object_pairs_hook=lambda pairs: (seen.append(pairs), dict(pairs))[1])
    except (ValueError, TypeError) as e:
        return None, f"the reply is not a complete record: {str(e)[:80]}"
    for pairs in seen:
        names = [k for k, _ in pairs]
        if len(names) != len(set(names)):
            return None, "a key is repeated"
    return (record, None) if isinstance(record, dict) else (None, "the reply is not a record")


def shape(record):
    """What is wrong with the record's own structure, or nothing."""
    extra = sorted(set(record) - set(FIELDS))
    if extra:
        return "a field that is not part of the reply: " + ", ".join(extra)
    missing = [f for f in FIELDS if f not in record]
    if missing:
        return "a field is missing: " + ", ".join(missing)
    if record["decision"] not in DECISIONS:
        return f"{record['decision']!r} is not one of the four decisions"
    criteria = record.get("criteria")
    if not isinstance(criteria, dict) or sorted(criteria) != sorted(PARTS):
        return "the criteria are not mode, industry and market"
    if not isinstance(record.get("evidence"), list) or len(record["evidence"]) > 64:
        return "the evidence is not a list of at most 64 references"
    if record["decision"] == "clarify":
        if record.get("ask_for") not in PARTS:
            return "a clarification has to say which of the three fields is missing"
    elif record.get("ask_for") is not None:
        return "ask_for is set on an answer that is not a clarification"
    return None


def refs(record):
    """Every reference the case's own records carry, so a citation can be checked for existence."""
    found = set()
    for part in ("member", "policy"):
        if (record.get(part) or {}).get("ref"):
            found.add(record[part]["ref"])
    for part in ("events", "companies"):
        for item in record.get(part) or []:
            if item.get("ref"):
                found.add(item["ref"])
    return found


@add(
    "answer_checker", "Symbolic verification", "around",
    "Holds the answer to the owner's format while it is written, then checks the finished answer against the records. The answer is never edited.",
    "Parses the reply strictly, then checks its structure, the criteria it claims to have resolved, "
    "whether the decision follows from the records, and whether every citation exists exactly once.",
    [need("exam", "other", "The owner's verifier.jsonl: answers with the failure each one should raise"),
     need("shape", "schema", "The answer format the prediction must obey", required=False),
     need("tables", "table", "Any number of the owner's tables, to confirm a cited record exists",
          required=False)],
    [setting("strict", "Fail on any unknown record", "flag"),
     setting("checks", "Which checks to run", "text")],
    stage="verification",
    proof="The checker passes the owner's own exam before it is used on any model answer.",
)  # fmt: skip
class AnswerChecker(Bound):
    """The owner's checks, as code that runs beside the model and never inside it."""

    def wanted(self):
        """Which checks to run, from the design's own property. Empty means all of them."""
        named = [c.strip() for c in str(self.settings.get("checks") or "").split(",") if c.strip()]
        return [c for c in ORDER if not named or c in named]

    def verdict(self, answer, record=None, expected=None):
        """(one of pass, format, criteria, reason, evidence; what was found, in words).

        `record` is the case's own records, and `expected` the reviewed answer. Without them only
        the structure can be judged, and the checker says so rather than reporting a pass.
        """
        run = self.wanted()
        got, why = parsed(answer)
        if "format" in run:
            if why:
                return "format", why
            if problem := shape(got):
                return "format", problem
        elif got is None:
            return "format", why or "the reply is not a record"
        if expected:
            if "criteria" in run and got.get("criteria") != expected.get("criteria"):
                wrong = [p for p in PARTS if got.get("criteria", {}).get(p) != expected["criteria"].get(p)]
                return "criteria", "the request was read wrongly: " + ", ".join(wrong)
            if "reason" in run and (got.get("decision") != expected.get("decision")
                                    or got.get("reason") != expected.get("reason")):
                return "reason", (f"the records give {expected.get('decision')}/{expected.get('reason')}, "
                                  f"the reply says {got.get('decision')}/{got.get('reason')}")
        if "evidence" in run:
            listed = got.get("evidence") or []
            if len(listed) != len(set(listed)):
                return "evidence", "a record is cited more than once"
            if record is not None:
                known = refs(record)
                if outside := [r for r in listed if r not in known]:
                    if self.settings.get("strict") is not False:
                        return "evidence", "cited but not in the input: " + ", ".join(sorted(outside)[:4])
            if expected and (short := [r for r in (expected.get("evidence") or []) if r not in listed]):
                return "evidence", "the outcome requires records the reply leaves out: " + ", ".join(short[:4])
        if expected is None and record is None:
            return "pass", "only the structure was checked: this case carried no records to compare with"
        return "pass", ""

    def schema(self, case):
        """The answer format, so a model that can be held to it is held to it while it writes.

        The owner's paper puts this inside verification rather than beside it: "the prediction
        must obey the answer schema, refer only to available records and support the stated
        conclusion". Checking a format after the fact and never enforcing it is half the job.
        """
        found = self.files.get("shape")
        if isinstance(found, (str, bytes)):
            import json as _json

            found = _json.loads(found)
        return found if isinstance(found, dict) else None

    def after(self, case, prediction):
        """What the checks found about the finished answer. Nothing about the answer is changed.

        `checks` is a list of {name, ok, detail}, which is the shape the lab adds to a result. A
        dict here is silently taken apart into its keys, so the shape matters as much as the verdict.
        """
        record = getattr(case, "record", None) or getattr(case, "raw", None)
        expected = getattr(case, "key", None) or getattr(case, "expected", None)
        verdict, why = self.verdict(
            prediction, record if isinstance(record, dict) else None,
            expected if isinstance(expected, dict) else None,
        )
        # Every check that ran is reported. The one the verdict names is the one that failed; the
        # checks before it in the order passed, and the ones after it never ran.
        run, out = self.wanted(), []
        stopped = run.index(verdict) if verdict in run else len(run)
        for i, name in enumerate(run):
            out.append(dict(name=NAMES.get(name, name), ok=i < stopped,
                            detail="" if i < stopped else why if i == stopped else "not reached"))
        return dict(checks=out, assisted=None, verdict=verdict)
