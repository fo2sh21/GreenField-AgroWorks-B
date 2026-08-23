"""Message pruning utilities for the short-term buffer.

Extracted from context_eval/strategies/observation_masking.py so the
runtime memory system is decoupled from the evaluation module.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Msg:
    """Lightweight message type used by the memory pruning layer."""
    role: str
    content: str


MASK_TEXT = "[tool output omitted -- superseded by later result]"


def mask_old_tool_outputs(messages: list[Msg], keep_last_n_tool_outputs: int = 3) -> list[Msg]:
    """Keep ALL dialogue (user/assistant) turns intact, mask all but the most
    recent N tool-output messages, replacing their content with a placeholder."""
    tool_indices = [i for i, m in enumerate(messages) if m.role == "tool"]
    keep_indices = set(tool_indices[-keep_last_n_tool_outputs:]) if tool_indices else set()

    result = []
    for i, m in enumerate(messages):
        if m.role == "tool" and i not in keep_indices:
            result.append(Msg("tool", MASK_TEXT))
        else:
            result.append(m)
    return result
