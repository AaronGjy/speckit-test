"""Deterministic context assembly with an auditable truncation strategy."""

from __future__ import annotations

from .models import ChatMessage, ContextWindow

SYSTEM_PROMPT_COST = 2


def _estimate_tokens(content: str) -> int:
    return max(1, len(content))


def assemble_context(
    messages: list[ChatMessage],
    *,
    token_budget: int,
    context_limit: int,
) -> ContextWindow:
    """Keep the most recent messages that fit the budget.

    Original messages are never deleted; this only decides what is sent to
    the model. The result records the exact rule and included message ids.
    """
    budget = min(token_budget, context_limit)
    remaining = budget - SYSTEM_PROMPT_COST
    selected: list[ChatMessage] = []
    truncated = False

    for message in reversed(messages):
        cost = _estimate_tokens(message.content)
        if cost > remaining:
            truncated = True
            continue
        selected.append(message)
        remaining -= cost

    selected.reverse()
    return ContextWindow(
        system_prompt_version="v1",
        token_budget=budget,
        included_message_ids=[m.id for m in selected],
        truncated=truncated,
        strategy="keep-recent",
    )
