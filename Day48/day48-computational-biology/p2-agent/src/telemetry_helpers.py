from contextlib import contextmanager
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

@contextmanager
def agent_span(agent_name: str):
    tracer = trace.get_tracer("p2-agent")
    with tracer.start_as_current_span(f"p2.agent.{agent_name}") as span:
        span.set_attribute("agent.name", agent_name)
        try:
            yield span
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR, "Agent execution failed"))
            raise
