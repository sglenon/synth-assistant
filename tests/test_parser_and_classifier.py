from pathlib import Path

import fitz

from chemxai_literature.classifiers import SectionClassifier
from chemxai_literature.providers import PyMuPDFParser
from chemxai_literature.schemas.base import SectionLabel


def test_parser_preserves_pages_and_classifier_labels(tmp_path: Path):
    pdf_path = tmp_path / "paper.pdf"

    document = fitz.open()
    page1 = document.new_page()
    page1.insert_text((72, 72), "Abstract\nA new ligand was prepared.")
    page2 = document.new_page()
    page2.insert_text(
        (72, 72),
        "Experimental\nThe mixture was refluxed in ethanol for 4 h. Yield 78%.",
    )
    document.save(pdf_path)
    document.close()

    paper = PyMuPDFParser(min_page_text_chars=10).parse(pdf_path, "paper_001")
    classified = SectionClassifier().classify(paper)

    assert [page.page for page in classified.page_segments] == [1, 2]
    assert SectionLabel.ABSTRACT in classified.page_segments[0].labels
    assert SectionLabel.SYNTHESIS_PROCEDURE in classified.page_segments[1].labels
