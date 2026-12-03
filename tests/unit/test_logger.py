from __future__ import annotations

import json
import logging
import re
import sys
from collections.abc import Iterator
from uuid import UUID

import pytest

from core.logger import ColorFormatter, JsonFormatter, fmt, log_context, setup_logging


@pytest.fixture
def root_logger(monkeypatch: pytest.MonkeyPatch) -> Iterator[logging.Logger]:
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    root = logging.getLogger()
    saved_handlers, saved_level = list(root.handlers), root.level
    yield root
    root.handlers, root.level = saved_handlers, saved_level


def lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().err.strip().splitlines()


def make_record(msg: str, *, exc: bool = False) -> logging.LogRecord:
    exc_info = None
    if exc:
        try:
            raise ValueError("GET /forecast?latitude=10.78 boom")
        except ValueError:
            exc_info = sys.exc_info()
    level = logging.ERROR if exc else logging.INFO
    return logging.getLogger("t").makeRecord("t", level, __file__, 7, msg, None, exc_info, "plan")


def test_line_shows_time_file_level_and_message(root_logger, capsys):
    setup_logging()
    logging.getLogger("jobs.worker").info("started %s", "w1")
    (line,) = lines(capsys)
    assert re.fullmatch(r"\d\d:\d\d:\d\d \| tests/unit/test_logger\.py \| INFO \| started w1", line)


def test_log_context_appends_fields_inside_block_and_drops_them_after(root_logger, capsys):
    setup_logging()
    log = logging.getLogger("t")
    trip_id = UUID("11111111-1111-1111-1111-111111111111")
    with log_context(trip_id=trip_id, job_id="j1"):
        log.info("inside")
    log.info("outside")
    inside, outside = lines(capsys)
    assert inside.endswith(f"| inside | trip_id={trip_id} job_id=j1")
    assert outside.endswith("| outside")


def test_nested_log_context_merges_and_restores_outer_fields(root_logger, capsys):
    setup_logging()
    log = logging.getLogger("t")
    with log_context(request_id="r1"):
        with log_context(model_id="m1"):
            log.info("both")
        log.info("outer only")
    both, outer = lines(capsys)
    assert both.endswith("| both | request_id=r1 model_id=m1")
    assert outer.endswith("| outer only | request_id=r1")


def test_setup_logging_twice_keeps_one_handler_and_reads_level_from_env(
    root_logger, capsys, monkeypatch
):
    setup_logging()
    monkeypatch.setenv("LOG_LEVEL", "warning")
    setup_logging()
    logging.getLogger("t").info("hidden")
    logging.getLogger("t").warning("shown")
    assert [line.split(" | ")[-1] for line in lines(capsys)] == ["shown"]


def test_unknown_log_level_falls_back_to_info(root_logger, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "LOUD")
    setup_logging()
    assert root_logger.level == logging.INFO


def test_exception_text_follows_the_line_with_context_on_the_first_line(root_logger, capsys):
    setup_logging()
    with log_context(request_id="r1"):
        try:
            raise ValueError("boom")
        except ValueError:
            logging.getLogger("t").exception("failed")
    out = lines(capsys)
    assert out[0].endswith("| failed | request_id=r1")
    assert out[-1] == "ValueError: boom"


def test_color_wraps_the_line_in_the_level_color():
    formatter = ColorFormatter(use_color=True)
    record = logging.LogRecord("t", logging.WARNING, __file__, 1, "careful", None, None)
    assert formatter.format(record).startswith("\033[33m")
    assert formatter.format(record).endswith("\033[0m")


def test_uvicorn_lines_go_through_the_same_format_named_by_logger(root_logger, capsys):
    loggers = [logging.getLogger(name) for name in ("uvicorn", "uvicorn.access")]
    saved = [(lg.handlers, lg.propagate) for lg in loggers]
    for lg in loggers:
        lg.handlers, lg.propagate = [logging.StreamHandler()], False
    try:
        setup_logging()
        access = logging.getLogger("uvicorn.access")
        record = access.makeRecord(
            "uvicorn.access",
            logging.INFO,
            "/elsewhere/uvicorn/h11_impl.py",
            1,
            '%s - "%s %s HTTP/%s" %d',
            ("127.0.0.1:1", "GET", "/trips/x", "1.1", 200),
            None,
        )
        access.handle(record)
        (line,) = lines(capsys)
    finally:
        for lg, (handlers, propagate) in zip(loggers, saved, strict=True):
            lg.handlers, lg.propagate = handlers, propagate
    assert re.fullmatch(
        r'\d\d:\d\d:\d\d \| uvicorn\.access \| INFO \| 127\.0\.0\.1:1 - "GET /trips/x HTTP/1\.1" 200',
        line,
    )


def test_fmt_renders_collections_as_json_and_others_as_text():
    assert fmt({"city": "Huế", "days": 3}) == '{"city": "Huế", "days": 3}'
    assert fmt([1, 2], pretty=True) == "[\n  1,\n  2\n]"
    assert fmt(42) == "42"


def test_coordinates_in_query_strings_are_redacted(root_logger, capsys):
    setup_logging()
    log = logging.getLogger("httpx")
    log.info("HTTP Request: GET https://h/reverse?format=jsonv2&lat=10.78&lon=-106.7&zoom=10")
    log.info("GET /weather/current?latitude=10.78&longitude=106.7&language=vi")
    first, second = lines(capsys)
    assert first.endswith("GET https://h/reverse?format=jsonv2&lat=*&lon=*&zoom=10")
    assert second.endswith("GET /weather/current?latitude=*&longitude=*&language=vi")


def test_redaction_keeps_words_that_only_end_in_lat():
    formatter = ColorFormatter(use_color=False)
    record = logging.makeLogRecord({"msg": "flat=3 plateau ok", "levelno": logging.INFO})
    assert "flat=3 plateau ok" in formatter.format(record)


def test_coordinates_in_exception_text_are_redacted(root_logger, capsys):
    setup_logging()
    try:
        raise RuntimeError("GET https://h/forecast?latitude=10.78&longitude=106.7 failed")
    except RuntimeError:
        logging.getLogger("api").exception("unexpected error")
    text = capsys.readouterr().err
    assert "latitude=*&longitude=*" in text
    assert "10.78" not in text


def test_json_formatter_one_line_with_context():
    rec = make_record("plan failed lat=21.0", exc=True)
    with log_context(job_id=42):
        line = JsonFormatter().format(rec)
    data = json.loads(line)
    assert "\n" not in line
    assert data["level"] == "ERROR" and data["func"] and data["ctx"] == {"job_id": "42"}
    assert "lat=*" in data["msg"] and data["exc"].startswith("Traceback")


def test_setup_logging_picks_json(root_logger, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    setup_logging()
    assert any(isinstance(h.formatter, JsonFormatter) for h in logging.getLogger().handlers)
    monkeypatch.setenv("ENVIRONMENT", "dev")
    setup_logging()
    assert not any(isinstance(h.formatter, JsonFormatter) for h in logging.getLogger().handlers)


def test_setup_logging_switching_format_keeps_one_handler(root_logger, monkeypatch):
    setup_logging()
    monkeypatch.setenv("ENVIRONMENT", "Production")
    setup_logging()
    ours = [
        h for h in root_logger.handlers if isinstance(h.formatter, ColorFormatter | JsonFormatter)
    ]
    assert len(ours) == 1 and isinstance(ours[0].formatter, JsonFormatter)


def test_text_format_is_unchanged_when_environment_unset(root_logger, capsys):
    setup_logging()
    assert not any(isinstance(h.formatter, JsonFormatter) for h in root_logger.handlers)
    logging.getLogger("t").info("plain")
    (line,) = lines(capsys)
    assert re.fullmatch(r"\d\d:\d\d:\d\d \| tests/unit/test_logger\.py \| INFO \| plain", line)


def test_json_has_exact_keys_utc_ms_ts_and_no_exc_or_ctx_when_absent():
    data = json.loads(JsonFormatter().format(make_record("Lên kế hoạch cho Huế")))
    assert list(data) == ["ts", "level", "logger", "file", "line", "func", "msg"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", data["ts"])
    assert data["file"] == "tests/unit/test_logger.py" and data["line"] == 7
    assert data["func"] == "plan" and data["logger"] == "t"


def test_json_keeps_non_ascii_text_as_is():
    line = JsonFormatter().format(make_record("Lên kế hoạch cho Huế"))
    assert "Lên kế hoạch cho Huế" in line
    assert json.loads(line)["msg"] == "Lên kế hoạch cho Huế"


def test_json_redacts_coordinates_in_exception_text():
    data = json.loads(JsonFormatter().format(make_record("failed", exc=True)))
    assert "latitude=*" in data["exc"] and "10.78" not in data["exc"]
