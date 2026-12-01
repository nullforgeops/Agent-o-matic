"""Pure context allocation; callers supply token counts, including framing.

This is not a tokenizer or a provider-enforced limit. Mandatory policy is
never truncated. A rejected plan must not be sent to a model.
"""
from dataclasses import dataclass


def _integer(name, value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class ContextItem:
    key: str
    tokens: int
    required: bool = False
    priority: int = 0

    def __post_init__(self):
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("key must be nonempty")
        _integer("tokens", self.tokens, 1)
        _integer("priority", self.priority)
        if type(self.required) is not bool:
            raise ValueError("required must be boolean")


@dataclass(frozen=True)
class ContextPlan:
    selected: tuple[str, ...]
    omitted: tuple[str, ...]
    input_tokens: int
    remaining_tokens: int


def plan_context(items, *, window, output_reserve, overhead=0):
    """Reserve output and framing, then fit whole items by descending priority.

    Return keys in original order for stable prompt assembly. Raise on
    invalid inputs or mandatory overflow; never silently drop policy.
    """
    _integer("window", window, 1)
    _integer("output_reserve", output_reserve, 1)
    _integer("overhead", overhead)
    items = tuple(items)
    if any(not isinstance(item, ContextItem) for item in items):
        raise ValueError("items must be ContextItem instances")
    if len({item.key for item in items}) != len(items):
        raise ValueError("duplicate context key")
    capacity = window - output_reserve - overhead
    required = {item.key for item in items if item.required}
    used = sum(item.tokens for item in items if item.required)
    if capacity < used:
        raise ValueError("mandatory context exceeds input budget")
    selected = set(required)
    for item in sorted(items, key=lambda item: -item.priority):
        if not item.required and item.tokens <= capacity - used:
            selected.add(item.key)
            used += item.tokens
    return ContextPlan(
        tuple(item.key for item in items if item.key in selected),
        tuple(item.key for item in items if item.key not in selected),
        used + overhead,
        capacity - used,
    )
