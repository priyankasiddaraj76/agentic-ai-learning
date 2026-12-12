
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterator

from dotenv import load_dotenv
from langfuse import get_client, propagate_attributes

from functools import wraps

load_dotenv()

langfuse = get_client()


@contextmanager
def start_workflow_trace(
    thread_id: str,
    exception_id: str,
    exception_type: str,
):
    with langfuse.start_as_current_observation(
        name="p2-exception-workflow",
        as_type="agent",
        input={
            "exception_id": exception_id,
            "exception_type": exception_type,
        },
    ) as observation:

        with workflow_attributes(
            thread_id=thread_id,
            exception_id=exception_id,
        ):
            try:
                yield observation
            except Exception as exc:
                observation.update(
                    level="ERROR",
                    status_message=type(exc).__name__,
                )
                raise


@contextmanager
def workflow_attributes(
    thread_id: str,
    exception_id: str,
) -> Iterator[None]:
    """
    Propagate stable identifiers and metadata to child observations.
    """
    with propagate_attributes(
        session_id=thread_id,
        metadata={
            "thread_id": thread_id,
            "exception_id": exception_id,
            "project": "computational-biology-p2",
        },
        tags=["p2", "computational-biology"],
    ):
        yield


@contextmanager
def trace_step(
    name: str,
    input_data: dict[str, Any] | None = None,
) -> Iterator[Any]:
    """
    Record a named graph step or tool operation.
    """
    with langfuse.start_as_current_observation(
        name=name,
        as_type="span",
        input=input_data or {},
    ) as observation:
        try:
            yield observation
        except Exception as exc:
            observation.update(
                level="ERROR",
                status_message=type(exc).__name__,
            )
            raise


def flush_traces() -> None:
    """
    Ensure buffered observations are sent before process exit.
    """
    langfuse.flush()

def traced_agent(agent_name: str):
    """
    Decorator for recording an agent's execution time,
    input metadata, output metadata and errors.
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(self, state, *args, **kwargs):
            exception_id = state.get("exception_id")

            with trace_step(
                name=f"{agent_name}-agent",
                input_data={
                    "exception_id": exception_id,
                    "agent": agent_name,
                },
            ) as observation:

                try:
                    result = await func(
                        self, state, *args, **kwargs
                    )

                    observation.update(
                        output={
                            "agent": agent_name,
                            "status": "success",
                        }
                    )

                    return result

                except Exception as exc:
                    observation.update(
                        level="ERROR",
                        status_message=str(exc)[:300],
                    )
                    raise

        return wrapper

    return decorator