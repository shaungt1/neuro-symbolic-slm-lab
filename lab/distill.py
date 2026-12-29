"""Decision distillation: teach the teacher's preference among the possible decisions.

The reviewed answer stays the main training target. At the one position where the decision is
written, the student also learns how strongly the teacher preferred each allowed value. The method
follows section 7 of docs/Gemma-4-Model-Engineering.md.
"""

import re
from typing import get_args

from .usecases.mentor import Prediction

DECISIONS = get_args(Prediction.model_fields["decision"].annotation)
TEMPERATURE = 2.0


def boundary(prefix, full):
    """Prompt tokens and answer tokens, using the prompt exactly as it looks when generating.

    The 12B template opens an empty thought block when generating but leaves it out when it
    renders a finished conversation. The answer must follow the generation form.
    """
    shared = 0
    while shared < min(len(prefix), len(full)) and prefix[shared] == full[shared]:
        shared += 1
    if not shared or shared == len(full):
        raise ValueError("Invalid chat template boundary")
    return prefix, full[shared:]


def encode(tokenizer, prompt, answer):
    user = [dict(role="user", content=prompt)]
    prefix = tokenizer.apply_chat_template(
        user, add_generation_prompt=True, tokenize=True, return_dict=False
    )
    full = tokenizer.apply_chat_template(
        user + [dict(role="assistant", content=answer)], tokenize=True, return_dict=False
    )
    return boundary(prefix, full)


def site(tokenizer, prompt, answer):
    """Where the decision starts: (tokens before it, first token of each option, right option)."""
    found = re.search(r'"decision"\s*:\s*"(\w+)"', answer)
    if not found or found[1] not in DECISIONS:
        raise ValueError("Decision distillation needs reviewed answers with a decision field")
    start, end = found.span(1)
    variants = [
        encode(tokenizer, prompt, answer[:start] + option + answer[end:])[1]
        for option in DECISIONS
    ]
    at = next(i for i, column in enumerate(zip(*variants)) if len(set(column)) > 1)
    tokens = [v[at] for v in variants]
    if len(set(tokens)) < len(tokens):
        raise ValueError("This tokenizer does not separate the decisions at their first token")
    prefix = encode(tokenizer, prompt, answer)[0]
    return [*prefix, *variants[0][:at]], tokens, DECISIONS.index(found[1])


def signals(tokenizer, model, records):
    """The teacher's four-way distribution per record, or None where it prefers a wrong one."""
    import torch

    out = []
    for n, record in enumerate(records, 1):
        ids, tokens, right = site(tokenizer, record.prompt, record.answer)
        with torch.inference_mode():
            logits = model(
                input_ids=torch.tensor([ids], device=model.device),
                use_cache=False, logits_to_keep=1,
            ).logits[0, -1, tokens].float()  # fmt: skip
        good = int(logits.argmax()) == right
        out.append((logits / TEMPERATURE).softmax(-1).tolist() if good else None)
        print(f"teacher {n}/{len(records)} {'used' if good else 'wrong, not used'}", flush=True)
    return out


def loss(logits, tokens, target):
    """Difference between student and teacher over the allowed decisions."""
    import torch

    student = (logits[tokens].float() / TEMPERATURE).log_softmax(-1)
    teacher = torch.tensor(target, device=student.device)
    return TEMPERATURE**2 * torch.nn.functional.kl_div(student, teacher, reduction="sum")
