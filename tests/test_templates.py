import datetime
from html.parser import HTMLParser
from typing import cast
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from prometheus_client import CollectorRegistry

from sagemcom_f3896_client import templates
from sagemcom_f3896_client.client import SagemcomModemSessionClient
from sagemcom_f3896_client.exporter import Exporter
from sagemcom_f3896_client.models import EventLogItem

_VOID_ELEMENTS = frozenset({"meta", "link", "br", "hr", "img", "input"})


class _DocumentProbe(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.doctypes: list[str] = []
        self.stack: list[str] = []
        self.mismatched_endtags: list[tuple[str, str | None]] = []
        self.html_attrs: dict[str, str | None] = {}
        self.meta_tags: list[tuple[str | None, dict[str, str | None]]] = []
        self.style_parents: list[str | None] = []
        self.style_chunks: list[str] = []
        self.table_parents: list[str | None] = []
        self.captions: list[str] = []
        self.thead_th_cells: list[tuple[dict[str, str | None], str]] = []
        self.thead_td_count = 0
        self.emph_count = 0
        self.tbody_row_count = 0
        self.tbody_strong_texts: list[str] = []
        self.main_count = 0
        self.footer_count = 0
        self.body_direct_tags: list[str] = []
        self.h1_in_main = False
        self.metrics_link_in_main = False
        self.table_in_main = False
        self.footer_has_repo_link = False
        self._capture_target: str | None = None
        self._capture_buf: list[str] = []
        self._pending_th_attrs: dict[str, str | None] = {}

    def handle_decl(self, decl: str) -> None:
        self.doctypes.append(decl.strip().lower())

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        parent = self.stack[-1] if self.stack else None

        if parent == "body":
            self.body_direct_tags.append(tag)

        if tag == "html":
            self.html_attrs = attr_map
        elif tag == "meta":
            self.meta_tags.append((parent, attr_map))
        elif tag == "style":
            self.style_parents.append(parent)
        elif tag == "table":
            self.table_parents.append(parent)
            if "main" in self.stack:
                self.table_in_main = True
        elif tag == "caption" and "table" in self.stack:
            self._capture_target = "caption"
            self._capture_buf = []
        elif tag == "th" and "thead" in self.stack:
            self._capture_target = "th"
            self._capture_buf = []
            self._pending_th_attrs = attr_map
        elif tag == "td" and "thead" in self.stack:
            self.thead_td_count += 1
        elif tag == "emph":
            self.emph_count += 1
        elif tag == "tr" and "tbody" in self.stack:
            self.tbody_row_count += 1
        elif tag == "strong" and "tbody" in self.stack:
            self._capture_target = "strong"
            self._capture_buf = []
        elif tag == "main":
            self.main_count += 1
        elif tag == "footer":
            self.footer_count += 1
        elif tag == "h1" and "main" in self.stack:
            self.h1_in_main = True
        elif tag == "a":
            href = attr_map.get("href") or ""
            if href == "/metrics" and "main" in self.stack:
                self.metrics_link_in_main = True
            if "github.com/rknightion/sagemcom-f3896-py" in href and "footer" in self.stack:
                self.footer_has_repo_link = True

        if tag not in _VOID_ELEMENTS:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "caption" and self._capture_target == "caption":
            self.captions.append("".join(self._capture_buf).strip())
            self._capture_target = None
        elif tag == "th" and self._capture_target == "th":
            self.thead_th_cells.append((self._pending_th_attrs, "".join(self._capture_buf).strip()))
            self._capture_target = None
        elif tag == "strong" and self._capture_target == "strong":
            self.tbody_strong_texts.append("".join(self._capture_buf).strip())
            self._capture_target = None

        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.mismatched_endtags.append((tag, self.stack[-1] if self.stack else None))

    def handle_data(self, data: str) -> None:
        if self.stack and self.stack[-1] == "style":
            self.style_chunks.append(data)
        if self._capture_target is not None:
            self._capture_buf.append(data)


def _parse_html(markup: str) -> _DocumentProbe:
    probe = _DocumentProbe()
    probe.feed(markup)
    probe.close()
    return probe


def _sample_logs() -> list[EventLogItem]:
    base_time = datetime.datetime(2026, 1, 15, 12, 0, 0, tzinfo=datetime.UTC)
    return [
        EventLogItem(
            time=base_time,
            priority="error",
            message="SYNC Timing Synchronization failure",
        ),
        EventLogItem(
            time=base_time + datetime.timedelta(seconds=30),
            priority="notice",
            message="REGISTRATION COMPLETE",
        ),
    ]


def test_index_template_semantic_log_table_and_emphasis() -> None:
    probe = _parse_html(templates.index_template(_sample_logs()))

    assert probe.mismatched_endtags == []
    assert probe.stack == []
    assert probe.table_parents
    assert all(parent != "p" for parent in probe.table_parents)
    assert probe.captions == ["Event log"]
    assert probe.thead_td_count == 0
    assert probe.thead_th_cells == [
        ({"scope": "col"}, "Time"),
        ({"scope": "col"}, "Priority"),
        ({"scope": "col"}, "Message"),
    ]
    assert probe.emph_count == 0
    assert probe.tbody_row_count == 2
    assert probe.tbody_strong_texts == ["error"]

    css = "".join(probe.style_chunks)
    assert "emph" not in css
    assert "thead td" not in css
    assert "thead th" in css
    assert "text-align: left" in css
    assert "strong" in css


def test_index_template_empty_logs_renders_valid_table() -> None:
    probe = _parse_html(templates.index_template([]))

    assert probe.mismatched_endtags == []
    assert probe.stack == []
    assert probe.captions == ["Event log"]
    assert probe.thead_td_count == 0
    assert len(probe.thead_th_cells) == 3
    assert probe.tbody_row_count == 0


def test_index_template_document_metadata_and_landmarks() -> None:
    probe = _parse_html(templates.index_template(_sample_logs()))

    assert probe.doctypes == ["doctype html"]
    assert probe.html_attrs.get("lang") == "en"
    assert ("head", {"charset": "utf-8"}) in probe.meta_tags
    assert (
        "head",
        {"name": "viewport", "content": "width=device-width, initial-scale=1"},
    ) in probe.meta_tags
    assert probe.style_parents == ["head"]
    assert probe.main_count == 1
    assert probe.footer_count == 1
    assert probe.body_direct_tags == ["main", "footer"]
    assert probe.h1_in_main
    assert probe.metrics_link_in_main
    assert probe.table_in_main
    assert probe.footer_has_repo_link


@pytest.mark.asyncio
@pytest.mark.parametrize("with_logs", [True, False], ids=["populated", "empty"])
async def test_exporter_root_route_serves_accessible_html(with_logs: bool) -> None:
    modem = Mock(spec=SagemcomModemSessionClient)
    modem.modem_event_log = AsyncMock(return_value=_sample_logs() if with_logs else [])
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/")
        assert response.status == 200
        assert response.content_type == "text/html"
        probe = _parse_html(await response.text())

    assert probe.doctypes == ["doctype html"]
    assert probe.html_attrs.get("lang") == "en"
    assert probe.mismatched_endtags == []
    assert probe.stack == []
    assert probe.main_count == 1
    assert probe.footer_count == 1
    assert probe.thead_td_count == 0
    assert len(probe.thead_th_cells) == 3
    assert probe.emph_count == 0
    assert probe.tbody_row_count == (2 if with_logs else 0)
    assert probe.tbody_strong_texts == (["error"] if with_logs else [])
