from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph

from chemxai_literature.classifiers import SectionClassifier
from chemxai_literature.config import Settings
from chemxai_literature.pipeline.context import build_context, pages_from_evidence
from chemxai_literature.pipeline.linking import assemble_record
from chemxai_literature.pipeline.state import LiteratureState
from chemxai_literature.prompts import PromptRegistry
from chemxai_literature.providers import ChatProvider, PaperParser
from chemxai_literature.schemas.characterization import CharacterizationExtractionBatch
from chemxai_literature.schemas.paper import PaperSummaryOutput
from chemxai_literature.schemas.rationale import RationaleExtractionBatch
from chemxai_literature.schemas.synthesis import SynthesisExtractionBatch


class LiteratureOrchestrator:
    """Fixed, inspectable LangGraph for one paper."""

    def __init__(
        self,
        *,
        settings: Settings,
        parser: PaperParser,
        chat: ChatProvider,
        classifier: SectionClassifier,
        prompts: PromptRegistry,
    ):
        self.settings = settings
        self.parser = parser
        self.chat = chat
        self.classifier = classifier
        self.prompts = prompts
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(LiteratureState)
        graph.add_node("parse", self.parse_node)
        graph.add_node("classify", self.classify_node)
        graph.add_node("extract_synthesis", self.extract_synthesis_node)
        graph.add_node("extract_characterization", self.extract_characterization_node)
        graph.add_node("extract_rationale", self.extract_rationale_node)
        graph.add_node("summarize", self.summarize_node)
        graph.add_node("assemble", self.assemble_node)

        graph.add_edge(START, "parse")
        graph.add_edge("parse", "classify")
        graph.add_edge("classify", "extract_synthesis")
        graph.add_edge("extract_synthesis", "extract_characterization")
        graph.add_edge("extract_characterization", "extract_rationale")
        graph.add_edge("extract_rationale", "summarize")
        graph.add_edge("summarize", "assemble")
        graph.add_edge("assemble", END)
        return graph.compile()

    async def run(
        self,
        *,
        run_id: str,
        paper_id: str,
        source_path: Path,
        topic: str,
    ) -> LiteratureState:
        result = await self.graph.ainvoke(
            {
                "run_id": run_id,
                "paper_id": paper_id,
                "source_path": source_path,
                "topic": topic,
                "raw_llm_output": {},
            }
        )
        return result

    async def parse_node(self, state: LiteratureState) -> dict[str, Any]:
        paper = self.parser.parse(state["source_path"], state["paper_id"])
        return {"parsed_paper": paper}

    async def classify_node(self, state: LiteratureState) -> dict[str, Any]:
        paper = self.classifier.classify(state["parsed_paper"])
        return {"parsed_paper": paper}

    async def extract_synthesis_node(self, state: LiteratureState) -> dict[str, Any]:
        context = build_context(
            state["parsed_paper"],
            batch_name="synthesis",
            max_chars=self.settings.max_context_chars,
        )
        parsed, raw = await self.chat.extract(
            schema=SynthesisExtractionBatch,
            system_prompt=self.prompts.load("extract_synthesis"),
            user_prompt=self._user_prompt(state, "synthesis", context),
            model=self.settings.extraction_model,
        )
        self._ground_outputs(parsed.syntheses, state)
        return {
            "syntheses": parsed,
            "raw_llm_output": self._raw_update(state, "extract_synthesis", raw),
        }

    async def extract_characterization_node(
        self,
        state: LiteratureState,
    ) -> dict[str, Any]:
        context = build_context(
            state["parsed_paper"],
            batch_name="characterization",
            max_chars=self.settings.max_context_chars,
        )
        parsed, raw = await self.chat.extract(
            schema=CharacterizationExtractionBatch,
            system_prompt=self.prompts.load("extract_characterization"),
            user_prompt=self._user_prompt(state, "characterization", context),
            model=self.settings.extraction_model,
        )
        self._ground_outputs(parsed.characterizations, state)
        return {
            "characterizations": parsed,
            "raw_llm_output": self._raw_update(
                state,
                "extract_characterization",
                raw,
            ),
        }

    async def extract_rationale_node(self, state: LiteratureState) -> dict[str, Any]:
        context = build_context(
            state["parsed_paper"],
            batch_name="rationale",
            max_chars=self.settings.max_context_chars,
        )
        parsed, raw = await self.chat.extract(
            schema=RationaleExtractionBatch,
            system_prompt=self.prompts.load("extract_rationale"),
            user_prompt=self._user_prompt(state, "rationale", context),
            model=self.settings.reasoning_model,
        )
        self._ground_outputs(parsed.rationales, state)
        return {
            "rationales": parsed,
            "raw_llm_output": self._raw_update(state, "extract_rationale", raw),
        }

    async def summarize_node(self, state: LiteratureState) -> dict[str, Any]:
        context = build_context(
            state["parsed_paper"],
            batch_name="summary",
            max_chars=self.settings.max_context_chars,
        )
        extraction_snapshot = {
            "syntheses": state["syntheses"].model_dump(mode="json"),
            "characterizations": state["characterizations"].model_dump(mode="json"),
            "rationales": state["rationales"].model_dump(mode="json"),
        }
        user_prompt = (
            self._user_prompt(state, "summary", context)
            + "\n\nVALIDATED EXTRACTION SNAPSHOT:\n"
            + json.dumps(extraction_snapshot, ensure_ascii=False, indent=2)
        )
        parsed, raw = await self.chat.extract(
            schema=PaperSummaryOutput,
            system_prompt=self.prompts.load("summarize_paper"),
            user_prompt=user_prompt,
            model=self.settings.reasoning_model,
        )
        parsed.paper_id = state["paper_id"]
        parsed.source_file = state["source_path"].name
        if not parsed.source_pages:
            parsed.source_pages = sorted(
                {
                    page
                    for group in (
                        state["syntheses"].syntheses,
                        state["characterizations"].characterizations,
                        state["rationales"].rationales,
                    )
                    for page in pages_from_evidence(group)
                }
            )
        return {
            "summary": parsed,
            "raw_llm_output": self._raw_update(state, "summarize", raw),
        }

    async def assemble_node(self, state: LiteratureState) -> dict[str, Any]:
        record = assemble_record(
            paper=state["parsed_paper"],
            summary=state["summary"],
            syntheses=state["syntheses"].syntheses,
            characterizations=state["characterizations"].characterizations,
            rationales=state["rationales"].rationales,
        )
        return {"record": record}

    @staticmethod
    def _user_prompt(
        state: LiteratureState,
        task_name: str,
        context: str,
    ) -> str:
        return (
            f"RESEARCH TOPIC:\n{state['topic'].strip()}\n\n"
            f"TASK:\n{task_name}\n\n"
            f"PAPER ID: {state['paper_id']}\n"
            f"SOURCE FILE: {state['source_path'].name}\n\n"
            f"SOURCE CONTENT:\n{context}"
        )

    @staticmethod
    def _raw_update(
        state: LiteratureState,
        node_name: str,
        raw: str,
    ) -> dict[str, str]:
        updated = dict(state.get("raw_llm_output", {}))
        updated[node_name] = raw
        return updated

    @staticmethod
    def _ground_outputs(outputs: list[Any], state: LiteratureState) -> None:
        for output in outputs:
            output.paper_id = state["paper_id"]
            output.source_file = state["source_path"].name
            if not getattr(output, "source_pages", None):
                output.source_pages = pages_from_evidence([output])
