"""Steady-state parsing and normalization; input construction is outside timing."""

from pytest_benchmark.fixture import BenchmarkFixture

from zendev.message import normalize_message
from zendev.message.conventional import parse_conventional_commit

from .long_commit import EXPECTED, MESSAGE


def test_parse_long_commit(benchmark: BenchmarkFixture) -> None:
    parsed, issue = benchmark(parse_conventional_commit, MESSAGE)
    assert issue is None
    assert parsed == EXPECTED
    assert parsed.is_breaking


def test_normalize_commit(benchmark: BenchmarkFixture) -> None:
    message = "# template\r\nfeat(api): add export\r\n\r\nRetain body bytes.  \r\n\r\nRefs: #42\r\n"
    result = benchmark(normalize_message, message, commit=True)
    assert result.ok
    assert result.changed
    assert result.text == message.replace("feat(api):", "✨ feat(api):", 1)
