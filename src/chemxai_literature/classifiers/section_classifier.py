from __future__ import annotations

import re

from chemxai_literature.schemas.base import SectionLabel
from chemxai_literature.schemas.paper import PageSegment, ParsedPaperOutput


class SectionClassifier:
    """Assign multiple chemistry-aware labels to every page.

    This stage is deterministic. It reduces unnecessary LLM calls and remains easy to inspect.
    """

    _RULES: dict[SectionLabel, tuple[str, ...]] = {
        SectionLabel.METADATA: (
            r"\bdoi\b",
            r"\bkeywords?\b",
            r"\bcorresponding author\b",
        ),
        SectionLabel.ABSTRACT: (
            r"^\s*abstract\b",
            r"\babstract\b",
        ),
        SectionLabel.INTRODUCTION: (
            r"^\s*(?:\d+\.?\s*)?introduction\b",
            r"\bbackground\b",
        ),
        SectionLabel.SYNTHESIS_PROCEDURE: (
            r"\bexperimental\b",
            r"\bmaterials and methods\b",
            r"\bgeneral procedure\b",
            r"\bsynthesis of\b",
            r"\bpreparation of\b",
            r"\bwas refluxed\b",
            r"\bwas stirred\b",
            r"\brecrystalli[sz]ed\b",
            r"\byield\b",
            r"\bschiff base\b",
        ),
        SectionLabel.CHARACTERIZATION: (
            r"\bcharacteri[sz]ation\b",
            r"\bft[- ]?ir\b",
            r"\b1h\s*nmr\b",
            r"\b13c\s*nmr\b",
            r"\bmass spectr",
            r"\belemental analysis\b",
            r"\bmelting point\b",
            r"\bpxrd\b",
            r"\bsingle crystal\b",
        ),
        SectionLabel.BIOLOGICAL_TESTING: (
            r"\bbiological activ",
            r"\bantimicrobial\b",
            r"\bcytotoxic\b",
            r"\banticancer\b",
            r"\bcell line\b",
            r"\bIC50\b",
        ),
        SectionLabel.METAL_BINDING_STUDY: (
            r"\bmetal ion\b",
            r"\bselectivity\b",
            r"\bjob'?s plot\b",
            r"\bbinding constant\b",
            r"\bstoichiometr",
            r"\bcu\s*\(\s*ii\s*\)",
            r"\bzn\s*\(\s*ii\s*\)",
            r"\bni\s*\(\s*ii\s*\)",
        ),
        SectionLabel.PHOTOPHYSICAL_STUDY: (
            r"\buv[- ]?vis\b",
            r"\babsorption spectra?\b",
            r"\bfluorescen",
            r"\bemission spectra?\b",
            r"\bcolorimetric\b",
            r"\bchromogenic\b",
        ),
        SectionLabel.COMPUTATIONAL_METHOD: (
            r"\bdensity functional\b",
            r"\bdft\b",
            r"\bcomputational\b",
            r"\btheoretical calculation\b",
            r"\borca\b",
            r"\bgaussian\b",
        ),
        SectionLabel.DISCUSSION_RATIONALE: (
            r"\bresults and discussion\b",
            r"\bdiscussion\b",
            r"\bdue to\b",
            r"\battributed to\b",
            r"\bsuggests that\b",
            r"\bproposed mechanism\b",
        ),
        SectionLabel.CONCLUSION: (
            r"^\s*(?:\d+\.?\s*)?conclusions?\b",
            r"\bin conclusion\b",
        ),
        SectionLabel.REFERENCES: (
            r"^\s*references\b",
            r"^\s*bibliography\b",
        ),
        SectionLabel.COORDINATION_STUDY: (
            r"\bcomplex\b",
            r"\bcoordination compound\b",
            r"\bmetal complex\b",
            r"\bcoordinat",
        ),
        SectionLabel.CRYSTAL_STRUCTURE: (
            r"\bcrystal data\b",
            r"\brefinement\b",
            r"\bsingle.crystal\b",
            r"\bx-ray structure\b",
            r"\bortep\b",
        ),
        SectionLabel.INORGANIC_SYNTHESIS: (
            r"\bsol-gel\b",
            r"\bhydrothermal\b",
            r"\bsolvothermal\b",
            r"\bcalcin",
            r"\bautoclave\b",
            r"\bsolid.state\b",
            r"\bco-precipitation\b",
            r"\bannealing\b",
        ),
        SectionLabel.SUPPORTING_INFORMATION: (
            r"\bsupporting information\b",
            r"\bsupplementary\b",
            r"\bappendix\b",
        ),
    }

    def classify(self, paper: ParsedPaperOutput) -> ParsedPaperOutput:
        previous_labels: list[SectionLabel] = []

        for index, segment in enumerate(paper.page_segments):
            labels = self._classify_page(segment, first_page=index == 0)

            if not labels and previous_labels:
                labels = [
                    label
                    for label in previous_labels
                    if label not in {SectionLabel.METADATA, SectionLabel.ABSTRACT}
                ]

            segment.labels = labels or [SectionLabel.UNKNOWN]
            previous_labels = segment.labels

        return paper

    def _classify_page(self, segment: PageSegment, *, first_page: bool) -> list[SectionLabel]:
        text = segment.text.lower()
        heading_zone = "\n".join(segment.text.splitlines()[:20]).lower()
        labels: list[SectionLabel] = []

        if first_page:
            labels.append(SectionLabel.METADATA)

        reference_heading = re.search(r"(?im)^\s*(references|bibliography)\s*$", heading_zone)
        if reference_heading:
            return [SectionLabel.REFERENCES]

        for label, patterns in self._RULES.items():
            if label is SectionLabel.REFERENCES:
                continue
            score = sum(bool(re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)) for pattern in patterns)
            if score >= 1:
                labels.append(label)

        return list(dict.fromkeys(labels))
