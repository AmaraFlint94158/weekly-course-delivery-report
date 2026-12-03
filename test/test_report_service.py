from datetime import date

from src.report_service import CourseDelivery, ReportRequest, due_deliveries, render_markdown


def test_report_selects_unfinished_deadlines_in_next_week():
    request = ReportRequest(
        "2026-W43",
        date(2026, 10, 24),
        (
            CourseDelivery("Writing Lab", "Mina", "Lee", date(2026, 10, 27), False),
            CourseDelivery("Done Course", "Omar", "Rin", date(2026, 10, 26), True),
            CourseDelivery("Later Course", "Jae", "Sol", date(2026, 11, 20), False),
        ),
    )
    selected = due_deliveries(request)
    assert [item.course for item in selected] == ["Writing Lab"]
    assert "| Writing Lab | Mina | Lee | 2026-10-27 |" in render_markdown(request)
