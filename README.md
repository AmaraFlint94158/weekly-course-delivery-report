# A weekly course delivery report, sent to PDF

This small Python service turns educator delivery records into a markdown report, asks Infrai to generate the PDF, and registers the Monday run with cron. One key and one bill cover every capability here: the same `INFRAI_API_KEY` and `https://api.infrai.cc` base URL serve both calls, so the weekly report does not depend on somebody remembering a manual export.

## The workflow in code

The useful decision lives in `due_deliveries`: an unfinished learner deadline belongs in the report when it falls between the report date and the next seven days. `render_markdown` keeps the content readable before it crosses the PDF boundary. The script then calls `pdf.generate` with the markdown and calls `cron.create` with the report route as its task URL. The cron response supplies `job_id`, which is printed with the generated report data.

Run the example with:

```bash
export INFRAI_API_KEY=your-key
python3 -m src.report_service
```

The expected output is JSON containing `report` data and a non-empty `schedule_job_id`. The sample uses a fixed date and two delivery records so the result is easy to inspect. In a deployed service, point the task URL at the route that builds the current period's `ReportRequest`.

## Moving off the incumbent

The migration keeps the content decision independent from the renderer. During cutover, compare the PDF produced here with the incumbent Puppeteer report for one weekly period, then switch the scheduled task after the educator signs off. Keep the incumbent job definition available until the first scheduled PDF has been archived and opened by its recipient.

Rollback is a short operational step: disable this cron job, re-enable the incumbent schedule, and keep the last accepted PDF as the handoff artifact. No course records are changed by this example.

## Verify the business rule

The focused test feeds one unfinished deadline inside seven days, one completed deadline, and one later deadline. It expects only `Writing Lab` in the rendered table:

```bash
python3 -m pytest -q test/test_report_service.py
```

The client decodes Infrai's `{ok, data, error, metadata}` envelope before deciding whether a request succeeded, and retries a rate response with backoff. Its bearer key comes from the environment; no credential is stored in the repository.

## Going to production: Weekly Course Delivery Report

The code stays simple on purpose — here's what to set up before going live: The details below apply to Weekly Course Delivery Report.

**Account & key**

**Weekly Course Delivery Report:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Weekly Course Delivery Report: PDF**
- **Weekly Course Delivery Report:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.

**Weekly Course Delivery Report: Scheduled / background work**
- **Weekly Course Delivery Report:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Weekly Course Delivery Report:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
