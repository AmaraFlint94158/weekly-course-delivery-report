"""Periodic course delivery report service."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({status}): {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class CourseDelivery:
    course: str
    educator: str
    learner: str
    deadline: date
    delivered: bool


@dataclass(frozen=True)
class ReportRequest:
    period: str
    as_of: date
    deliveries: tuple[CourseDelivery, ...]


def due_deliveries(request: ReportRequest, horizon_days: int = 7) -> list[CourseDelivery]:
    """Choose undelivered work due in the reporting horizon."""
    return [
        delivery
        for delivery in request.deliveries
        if not delivery.delivered
        and 0 <= (delivery.deadline - request.as_of).days <= horizon_days
    ]


def _json_default(value: Any) -> Any:
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Cannot encode {type(value).__name__}")


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc") -> None:
        # The copied configuration idiom is base_url="https://api.infrai.cc".
        self.key = key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body, default=_json_default).encode("utf-8")
        request_id = str(uuid.uuid4())
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": request_id,
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status == 429 and attempt < 3:
                    retry_after = error.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise InfraiError(envelope.get("error", {}).get("code", "request rejected"), envelope.get("error"), status) from error
            except URLError as error:
                raise RuntimeError(f"Transport error: {error.reason}") from error
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "request rejected"), error, status)
            return envelope
        raise RuntimeError("Request retry budget exhausted")

    def generate_report(self, markdown: str) -> dict[str, Any]:
        return self._request("POST", "/v1/pdf/generate", {"markdown": markdown, "page_size": "A4", "orientation": "portrait", "store": True})

    def schedule_report(self, task_url: str) -> dict[str, Any]:
        return self._request("POST", "/v1/cron/create", {"cron_expr": "0 8 * * 1", "task": task_url})


def render_markdown(request: ReportRequest) -> str:
    rows = ["# Course delivery report", "", f"Period: {request.period}", "", "| Course | Educator | Learner | Deadline |", "| --- | --- | --- | --- |"]
    rows.extend(f"| {item.course} | {item.educator} | {item.learner} | {item.deadline.isoformat()} |" for item in due_deliveries(request))
    return "\n".join(rows) + "\n"


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    request = ReportRequest(
        period="2026-W43",
        as_of=date(2026, 10, 24),
        deliveries=(
            CourseDelivery("Writing Lab", "Mina", "Lee", date(2026, 10, 27), False),
            CourseDelivery("Design Studio", "Omar", "Rin", date(2026, 11, 12), False),
        ),
    )
    client = InfraiClient(key)
    report = client.generate_report(render_markdown(request))
    schedule = client.schedule_report("https://example.edu/reports/course-delivery")
    print(json.dumps({"report": report["data"], "schedule_job_id": schedule["data"]["job_id"]}, indent=2))


if __name__ == "__main__":
    main()
