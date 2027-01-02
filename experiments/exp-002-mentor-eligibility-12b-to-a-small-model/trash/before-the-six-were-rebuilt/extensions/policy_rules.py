"""Mentor policy rules — engine, defined in EXP-002.

Decides eligibility from the owner's own policy records instead of trusting the model. The decision
order and the evidence each outcome must cite are the owner's, written down in
Gemma-4-Applied-Neurosymbolic-Techniques, "Decision order and evidence rules". Nothing here is
invented: every branch below is one row of that table.

This file belongs to EXP-002 alone. No other experiment can see it, name it or borrow it. It reads
the case records the experiment already holds, so it needs no model call at all.
"""

from lab.capabilities import Bound, add, need, setting

# The owner's decision order. Each row is (what is checked, what it returns, why).
# A known failure takes precedence over an unknown organizational fact, so the order is not
# cosmetic: moving a row changes which reason a case is refused for.
ASK_ORDER = ("mode", "industry", "market")
MODES = ("mentoring", "consultation")


def missing(criteria):
    """The first field of the request that is still unresolved, in the owner's order."""
    return next((f for f in ASK_ORDER if not (criteria or {}).get(f)), None)


def cited(*records):
    """Each record's own id, once, grouped in the order the records were examined.

    Within a group the references are sorted, so reversing the input records cannot change the
    citation list. The owner's own notes allow references to be reordered, but a stable list costs
    nothing and makes two runs of the same case comparable. Repeating one fails strict scoring, so
    a reference already cited is never added again.
    """
    out = []
    for r in records:
        group = sorted(
            {(item or {}).get("ref") for item in (r if isinstance(r, list) else [r])} - {None} - set(out)
        )
        out.extend(group)
    return out


def matching(events, companies, criteria):
    """The leadership event that proves the requested industry and market, with its company.

    Returns (event, company) or (None, None). An event only counts when its company is on file with
    the requested industry: the market is the event's, the industry is the company's.

    Several events can qualify at once. The one with the lowest reference is chosen, never the first
    in the list, so reversing the order of the records cannot change which evidence is cited. The
    owner's own cases test exactly that, through the request field `reverse_events`.
    """
    by_ref = {c.get("company"): c for c in companies or []}
    fit = [
        (event, by_ref[event.get("company")])
        for event in events or []
        if event.get("company") in by_ref
        and event.get("market") == criteria.get("market")
        and by_ref[event.get("company")].get("industry") == criteria.get("industry")
    ]
    return min(fit, key=lambda pair: str(pair[0].get("ref"))) if fit else (None, None)


@add(
    "policy_rules", "Mentor policy rules", "both",
    "Decides eligibility from the owner's own policy table, instead of trusting the model.",
    "Reads the policy in force for the request, then runs the owner's eight checks in order and "
    "stops at the first one that decides. Cites exactly the records that decision requires.",
    [need("policies", "table", "The owner's policies.csv: allowed roles and minimums per association"),
     need("members", "table", "Role, years and availability per member and snapshot")],
    [setting("order", "Which test comes first", "choice"),
     setting("on_missing", "When a record is missing", "choice")],
    stage="verification",
    proof="Its decision matches the reviewed answer on every case where the records are complete.",
)  # fmt: skip
class PolicyRules(Bound):
    """The owner's rule engine. It decides from the records; the model's own answer is scored apart.

    `self.files` holds this experiment's policy and member tables. `self.settings` holds the two
    properties the design declared: which test comes first, and what to return when a record is
    missing.
    """

    def decide(self, record, criteria):
        """One case, decided by the records alone. Returns the owner's four-field answer.

        The branches are the owner's table, in its order:
          1 request unresolved -> clarify, request
          2 role not permitted -> ineligible, role
          3 years below the minimum (equality qualifies) -> ineligible, years
          4 availability explicitly false -> ineligible, unavailable
          5 no matching event, history complete -> ineligible, experience
          6 availability required and unknown -> insufficient, availability_unknown
          7 no matching event, history incomplete -> insufficient, history_unknown
          8 a matching event and everything passes -> eligible, match
        """
        member, policy = record.get("member") or {}, record.get("policy") or {}
        events, companies = record.get("events") or [], record.get("companies") or []
        answer = lambda decision, reason, evidence=(), ask=None: dict(  # noqa: E731
            decision=decision, reason=reason, criteria=dict(criteria), evidence=list(evidence), ask_for=ask
        )
        if gap := missing(criteria):  # 1. The member's own question to resolve. No citations.
            return answer("clarify", "request", (), gap)
        mode = policy.get(criteria["mode"]) or {}
        both = cited(member, policy)
        if criteria["mode"] not in MODES or not mode:
            # The request names a service this policy does not describe. Not a member failure.
            return answer(self.settings.get("on_missing") or "insufficient", "request", both)
        if member.get("role") not in (mode.get("roles") or []):  # 2. The service excludes this role.
            return answer("ineligible", "role", both)
        years, least = member.get("years"), mode.get("min_years") or 0
        if years is None:
            return answer(self.settings.get("on_missing") or "insufficient", "history_unknown", both)
        if years < least:  # 3. Equality qualifies, so only strictly below fails.
            return answer("ineligible", "years", both)
        if member.get("available") is False:  # 4. Explicit unavailability blocks a qualified person.
            return answer("ineligible", "unavailable", both)
        event, company = matching(events, companies, criteria)
        complete = member.get("history_complete")
        if not event and complete:  # 5. Every examined record is cited, each once.
            return answer("ineligible", "experience", cited(member, policy, events, companies))
        # 6. A known failure outranks an unknown fact, so this comes after the experience check.
        if policy.get("requires_available") and member.get("available") is None:
            return answer("insufficient", "availability_unknown", both)
        if not event:  # 7. History incomplete: the association has records to check.
            return answer("insufficient", "history_unknown", cited(member, policy, events, companies))
        return answer("eligible", "match", cited(member, policy, event, company))  # 8.

    def after(self, case, prediction):
        """What the rules decide, beside what the model said. The model's answer is never edited.

        The model supplies the criteria it read from the conversation; the rules supply the decision
        that follows from them. Scoring them apart is what separates reading the request from
        applying the policy, which is the whole point of the comparison.
        """
        record = getattr(case, "record", None) or getattr(case, "raw", None)
        if not isinstance(record, dict):
            return dict(assisted=None, why="This case carries no records, so the rules cannot decide it")
        criteria = (prediction or {}).get("criteria") if isinstance(prediction, dict) else None
        decided = self.decide(record, criteria or {})
        # The lab compares `outcome` field by field with the reviewed answer and shows `decision` on
        # its own. Both have to be here: a result without them cannot be scored.
        outcome = {k: v for k, v in decided.items() if k in ("decision", "reason", "evidence", "criteria")}
        return dict(assisted=dict(decided, outcome=outcome, decision=decided["decision"]))
