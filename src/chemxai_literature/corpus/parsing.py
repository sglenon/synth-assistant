"""Parser validation: test each PDF in a directory for successful parsing."""

from __future__ import annotations

from pathlib import Path

from chemxai_literature.providers.pymupdf_parser import PyMuPDFParser


def validate_parsing(
    papers_directory: Path,
    min_chars: int = 100,
) -> dict[str, tuple[str, int, str | None]]:
    """Attempt to parse every PDF in *papers_directory* and report results.

    For each ``*.pdf`` file, the function tries to parse it with
    :class:`~chemxai_literature.providers.pymupdf_parser.PyMuPDFParser`.
    On success the total character count across all pages is returned.

    Parameters
    ----------
    papers_directory:
        Directory containing ``.pdf`` files to validate.
    min_chars:
        Minimum total character count across all pages to consider a parse
        successful.  Defaults to ``100``.

    Returns
    -------
    dict
        Mapping of ``paper_id`` → ``(status, parsed_chars, error_message)``.

        - ``status`` is one of ``"ok"``, ``"low_text"``, or ``"error"``.
        - ``parsed_chars`` is the total character count (``0`` on error).
        - ``error_message`` is ``None`` on success, or the exception string.

    Raises
    ------
    FileNotFoundError
        If *papers_directory* does not exist.
    """
    if not papers_directory.exists():
        raise FileNotFoundError(f"Papers directory not found: {papers_directory}")

    parser = PyMuPDFParser()
    results: dict[str, tuple[str, int, str | None]] = {}

    for pdf in sorted(papers_directory.glob("*.pdf")):
        paper_id = pdf.stem
        try:
            parsed = parser.parse(pdf, paper_id=paper_id)
            total_chars = sum(len(seg.text) for seg in parsed.page_segments)
            if total_chars < min_chars:
                results[paper_id] = ("low_text", total_chars, None)
            else:
                results[paper_id] = ("ok", total_chars, None)
        except Exception as exc:  # noqa: BLE001
            results[paper_id] = ("error", 0, str(exc))

    return results


def generate_validation_report(
    validation_results: dict[str, tuple[str, int, str | None]],
) -> str:
    """Format a human-readable validation report from :func:`validate_parsing` output.

    Parameters
    ----------
    validation_results:
        Dict returned by :func:`validate_parsing`.

    Returns
    -------
    str
        Multi-line report string.
    """
    lines: list[str] = ["Parsing Validation Report", "=" * 40]
    ok = [pid for pid, (status, _, _) in validation_results.items() if status == "ok"]
    low = [pid for pid, (status, _, _) in validation_results.items() if status == "low_text"]
    errors = [pid for pid, (status, _, _) in validation_results.items() if status == "error"]

    lines.append(f"Total papers: {len(validation_results)}")
    lines.append(f"  OK        : {len(ok)}")
    lines.append(f"  Low text  : {len(low)}")
    lines.append(f"  Errors    : {len(errors)}")
    lines.append("")

    if low:
        lines.append("Low-text papers:")
        for pid in low:
            _, chars, _ = validation_results[pid]
            lines.append(f"  {pid}: {chars} chars")
        lines.append("")

    if errors:
        lines.append("Errored papers:")
        for pid in errors:
            _, _, msg = validation_results[pid]
            lines.append(f"  {pid}: {msg}")
        lines.append("")

    return "\n".join(lines)
