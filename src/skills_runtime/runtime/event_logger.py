"""Structured event collector for a single handle() run; bridges to Python logging."""

from skills_runtime.models.execution import EventLevel, EventPhase, RuntimeEvent


class RuntimeEventLogger:
    """Collects runtime events for one handle() call; optionally forwards to logging."""

    def __init__(self, bridge_to_logging: bool = True):
        self._events: list[RuntimeEvent] = []
        self._bridge_to_logging = bridge_to_logging

    def log(
        self,
        phase: EventPhase,
        level: EventLevel,
        message: str,
        **data: object,
    ) -> None:
        event = RuntimeEvent(phase=phase, level=level, message=message, data=dict(data))
        self._events.append(event)
        if self._bridge_to_logging:
            self._emit_to_logging(event)

    def events(self) -> list[RuntimeEvent]:
        return list(self._events)

    def _emit_to_logging(self, event: RuntimeEvent) -> None:
        import logging

        logger = logging.getLogger("skills_runtime")
        log_msg = f"[{event.phase}] {event.message}"
        if event.data:
            log_msg += " " + str(event.data)
        if event.level == "debug":
            logger.debug(log_msg)
        elif event.level == "info":
            logger.info(log_msg)
        elif event.level == "warning":
            logger.warning(log_msg)
        elif event.level == "error":
            logger.error(log_msg)
