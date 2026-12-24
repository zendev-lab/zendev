"""One parser input and expected result for both wall time and CPU simulation."""

from zendev.message.conventional import ConventionalCommit, ConventionalFooter, ConventionalHeader

BODY = "\n\n".join(f"Paragraph {index}: retain the original description." for index in range(100))
MESSAGE = f"feat(api)!: add export\n\n{BODY}\n\nBREAKING CHANGE: use v2\nRefs: #42"
EXPECTED = ConventionalCommit(
    header=ConventionalHeader(type="feat", scope="api", description="add export", breaking=True),
    body=BODY,
    footers=(ConventionalFooter("BREAKING CHANGE", "use v2"), ConventionalFooter("Refs", "#42")),
)
