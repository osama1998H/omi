from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

Handler = Callable[["Event"], None]


@dataclass(frozen=True)
class Event:
    name: str
    seq: int
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = {}
        self._history: list[Event] = []
        self.errors: list[tuple[Event, Exception]] = []

    def subscribe(self, name: str, handler: Handler) -> Callable[[], None]:
        self._handlers.setdefault(name, []).append(handler)

        def unsubscribe() -> None:
            handlers = self._handlers.get(name, [])
            if handler in handlers:
                handlers.remove(handler)

        return unsubscribe

    def publish(self, name: str, **payload: Any) -> Event:
        event = Event(name, len(self._history) + 1, dict(payload))
        self._history.append(event)
        for handler in list(self._handlers.get(name, [])) + list(self._handlers.get("*", [])):
            try:
                handler(event)
            except Exception as error:
                self.errors.append((event, error))
        return event

    def history(self, name: str | None = None) -> list[Event]:
        return [event for event in self._history if name is None or event.name == name]

    def clear(self) -> None:
        self._history.clear()
        self.errors.clear()
