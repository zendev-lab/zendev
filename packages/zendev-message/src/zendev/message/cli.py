"""File, Git, and CLI adapters for the message domain."""

from __future__ import annotations

from dataclasses import replace
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from zendev.core.diagnostics import Diagnostic, OutputFormat, ToolError, render_report
from zendev.core.markdown import markdown_session
from zendev.message.body import check_body
from zendev.message.commit import MessageProfile, check_git_message, check_message, normalize_git_message
from zendev.message.config import load_message_config
from zendev.message.git import comment_char as git_comment_char
from zendev.message.git import is_initial_commit
from zendev.message.normalization import normalize_message

app = typer.Typer(
    name="zendev-message",
    add_completion=False,
    no_args_is_help=True,
    pretty_exceptions_enable=False,
    rich_markup_mode=None,
)


class MessageScope(StrEnum):
    AUTO = "auto"
    TITLE = "title"
    BODY = "body"
    COMMIT = "commit"


@app.callback()
def _message() -> None:
    """Validate commit and pull-request messages."""


def input_is_single_line(text: str) -> bool:
    if text.endswith("\r\n"):
        text = text[:-2]
    elif text.endswith(("\r", "\n")):
        text = text[:-1]
    return "\n" not in text and "\r" not in text


def resolve_message_scope(scope: MessageScope, text: str) -> MessageScope:
    return (
        (MessageScope.TITLE if input_is_single_line(text) else MessageScope.COMMIT)
        if scope is MessageScope.AUTO
        else scope
    )


@app.command("check")
def check_command(
    source_file: Annotated[
        Path | None, typer.Argument(metavar="FILE", help="Message file; mutually exclusive with --text.")
    ] = None,
    text: Annotated[str | None, typer.Option("--text", help="Message text; mutually exclusive with FILE.")] = None,
    title: Annotated[bool, typer.Option("--title", help="Check exactly one title line.")] = False,
    body: Annotated[bool, typer.Option("--body", help="Check a pull-request body against its template.")] = False,
    commit: Annotated[
        bool, typer.Option("--commit", help="Use Git message cleanup and special-message rules.")
    ] = False,
    fix: Annotated[
        bool, typer.Option("--fix", help="Normalize unambiguous messages; write back FILE if supplied.")
    ] = False,
    config: Annotated[Path | None, typer.Option("--config", help="Explicit ZenDev configuration source.")] = None,
    profile: Annotated[
        MessageProfile | None, typer.Option("--profile", help="Override the title and commit profile.")
    ] = None,
    template: Annotated[Path | None, typer.Option("--template", help="Override the PR template for --body.")] = None,
    require_checklist: Annotated[
        bool | None,
        typer.Option("--require-checklist/--no-require-checklist", help="Require checked template rows with --body."),
    ] = None,
    checklist_section: Annotated[
        str | None, typer.Option("--checklist-section", help="Checklist H2 title for --body.")
    ] = None,
    fail_on_empty_checklist: Annotated[
        bool | None,
        typer.Option(
            "--fail-on-empty-checklist/--allow-empty-checklist",
            help="Fail when the template has no checked rows, with --body.",
        ),
    ] = None,
    output_format: Annotated[OutputFormat, typer.Option("--format", help="Output format.")] = OutputFormat.HUMAN,
) -> None:
    """Check FILE or --text using the selected message scope."""
    diagnostics: tuple[Diagnostic, ...] = ()
    summary: dict[str, object] | None = None
    success_message = "Check passed."
    exit_code = 0
    try:
        if (source_file is None) == (text is None):
            raise ToolError(Diagnostic("message.input", "Provide exactly one of FILE and --text."))
        if sum((title, body, commit)) > 1:
            raise ToolError(Diagnostic("message.scope", "--title, --body, and --commit are mutually exclusive."))
        if body and (profile is not None or fix):
            option = "--profile" if profile is not None else "--fix"
            raise ToolError(Diagnostic("message.options", f"{option} does not apply to --body."))
        if not body and any(
            value is not None for value in (template, require_checklist, checklist_section, fail_on_empty_checklist)
        ):
            raise ToolError(Diagnostic("message.options", "Template and checklist options require --body."))
        settings = load_message_config(config, profile=profile)
        payload = source_file.read_bytes().decode("utf-8") if source_file is not None else text
        assert payload is not None
        scope = (
            MessageScope.TITLE
            if title
            else MessageScope.BODY
            if body
            else MessageScope.COMMIT
            if commit
            else MessageScope.AUTO
        )
        scope = resolve_message_scope(scope, payload)
        comment_char = git_comment_char() if scope is MessageScope.COMMIT and source_file is not None else "#"
        initial = (
            commit
            and source_file is not None
            and settings.profile is MessageProfile.ZENDEV
            and is_initial_commit(source_file)
        )
        with markdown_session():
            if scope is MessageScope.BODY:
                template_path = template if template is not None else settings.template
                try:
                    template_text = template_path.read_text(encoding="utf-8")
                    diagnostics = check_body(
                        payload,
                        template_text,
                        require_checklist=settings.require_checklist
                        if require_checklist is None
                        else require_checklist,
                        checklist_section=checklist_section or settings.checklist_section,
                        fail_on_empty_checklist=settings.fail_on_empty_checklist
                        if fail_on_empty_checklist is None
                        else fail_on_empty_checklist,
                    )
                except (OSError, UnicodeError, ValueError) as error:
                    raise ToolError(Diagnostic("message.template", str(error), path=str(template_path))) from error
            elif scope is MessageScope.TITLE:
                if not input_is_single_line(payload):
                    diagnostics = (Diagnostic("message.title.multiline", "Title scope requires a single-line input."),)
            if scope is not MessageScope.BODY and not diagnostics:
                normalized = normalize_message(
                    payload,
                    profile=settings.profile,
                    commit=scope is MessageScope.COMMIT,
                    initial=initial,
                    comment_char=comment_char,
                    replacements=settings.replacements,
                )
                subject = ""
                if normalized.changed:
                    visible = (
                        normalize_git_message(normalized.text, comment_char=comment_char)
                        if scope is MessageScope.COMMIT
                        else normalized.text
                    )
                    subject = visible.splitlines()[0]
                if fix:
                    diagnostics = normalized.diagnostics
                    if normalized.changed:
                        if source_file is not None:
                            try:
                                source_file.write_bytes(normalized.text.encode("utf-8"))
                            except OSError as error:
                                raise ToolError(
                                    Diagnostic("message.input.write", str(error), path=str(source_file))
                                ) from error
                        success_message = "Normalized message: " + subject
                    summary = {"changed": normalized.changed, "text": normalized.text}
                elif normalized.changed:
                    checked = (
                        check_git_message(payload, profile=settings.profile, comment_char=comment_char, initial=initial)
                        if scope is MessageScope.COMMIT
                        else check_message(payload, profile=settings.profile)
                    )
                    diagnostics = tuple(
                        replace(item, hint=f"Suggested message: {subject}\nRun with --fix to apply.", fixable=True)
                        for item in checked.diagnostics
                    )
                else:
                    diagnostics = normalized.diagnostics
        if source_file is not None:
            diagnostics = tuple(replace(item, path=str(source_file)) for item in diagnostics)
        exit_code = 1 if diagnostics else 0
    except ToolError as error:
        diagnostics = (error.diagnostic,)
        exit_code = 2
    except (OSError, UnicodeError) as error:
        diagnostics = (Diagnostic("message.input.read", str(error), path=str(source_file) if source_file else None),)
        exit_code = 2
    report = render_report(
        diagnostics,
        command="message check",
        output_format=output_format,
        summary=summary,
        success_message=success_message,
    )
    stream = "stderr" if diagnostics and output_format is OutputFormat.HUMAN else "stdout"
    typer.echo(report, file=typer.get_text_stream(stream, encoding="utf-8"))
    if exit_code:
        raise typer.Exit(exit_code)


def main() -> None:
    app(prog_name="zendev-message")
