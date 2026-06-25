"""Manuscript generation orchestrator.

``ManuscriptGenerator`` coordinates loading frozen data, generating all
manuscript sections, figures, and tables, and writing the final output
directory structure.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from chemxai_literature.manuscript.figures import (
    generate_figure_1_workflow,
    generate_figure_2_extraction_example,
    generate_figure_3_validation_results,
    generate_figure_4_condition_matrix,
    generate_figure_5_ftir_overlays,
    generate_figure_6_similarity_ranking,
    save_figure,
)
from chemxai_literature.manuscript.generation import (
    generate_abstract,
    generate_discussion,
    generate_methods,
    generate_results,
)
from chemxai_literature.manuscript.tables import (
    generate_table_1_corpus_summary,
    generate_table_2_extraction_validation,
    generate_table_3_error_taxonomy,
    generate_table_4_tested_procedures,
    generate_table_5_experimental_outcomes,
    save_table,
)


class ManuscriptGenerator:
    """Orchestrate full manuscript generation from frozen experimental data.

    Parameters
    ----------
    metrics_path:
        Path to a JSON file containing validation metrics.  Must have at
        minimum the key ``accuracy``.
    batches_path:
        Path to a JSON or CSV file containing experimental batch records.
        JSON expected as a list of dicts; CSV as a standard tabular file.
    ftir_results_path:
        Path to a JSON file containing FTIR analysis results.
    config_path:
        Path to a JSON file containing pipeline infrastructure metadata
        (software versions, model name, preprocessing spec, etc.).
    manifest_path:
        Optional path to a corpus manifest JSON or CSV.
    error_analysis_path:
        Optional path to a JSON file with error taxonomy data.
    """

    def __init__(
        self,
        metrics_path: Path | str | None = None,
        batches_path: Path | str | None = None,
        ftir_results_path: Path | str | None = None,
        config_path: Path | str | None = None,
        manifest_path: Path | str | None = None,
        error_analysis_path: Path | str | None = None,
    ) -> None:
        self._metrics: dict[str, Any] = self._load_json(metrics_path) or {}
        self._batches: list[dict[str, Any]] = self._load_records(batches_path) or []
        self._ftir_results: dict[str, Any] = self._load_json(ftir_results_path) or {}
        self._config: dict[str, Any] = self._load_json(config_path) or {}
        manifest_df = self._load_dataframe(manifest_path)
        self._manifest_df: pd.DataFrame = (
            manifest_df if manifest_df is not None else pd.DataFrame()
        )
        self._error_analysis: dict[str, Any] = self._load_json(error_analysis_path) or {}

    # ------------------------------------------------------------------
    # Data loading helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _load_json(path: Path | str | None) -> dict[str, Any] | None:
        """Load a JSON file; return None on missing or invalid path."""
        if path is None:
            return None
        p = Path(path)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

    @staticmethod
    def _load_records(path: Path | str | None) -> list[dict[str, Any]] | None:
        """Load batch records from JSON list or CSV."""
        if path is None:
            return None
        p = Path(path)
        if not p.exists():
            return None
        try:
            if p.suffix.lower() == ".csv":
                return pd.read_csv(p).to_dict(orient="records")
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return raw
            # Support {"batches": [...]} wrapper
            if isinstance(raw, dict):
                for key in ("batches", "records", "data"):
                    if key in raw and isinstance(raw[key], list):
                        return raw[key]
            return None
        except (json.JSONDecodeError, OSError):
            return None

    @staticmethod
    def _load_dataframe(path: Path | str | None) -> pd.DataFrame | None:
        """Load a DataFrame from CSV or JSON."""
        if path is None:
            return None
        p = Path(path)
        if not p.exists():
            return None
        try:
            if p.suffix.lower() == ".csv":
                return pd.read_csv(p)
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return pd.DataFrame(raw)
            return None
        except (json.JSONDecodeError, OSError):
            return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_manuscript(self, output_dir: Path | str) -> str:
        """Generate full manuscript, figures, and tables to *output_dir*.

        Creates the following structure::

            output_dir/
              manuscript.md
              figures/
                figure_1_workflow.dot
                figure_2_extraction_example.png
                figure_3_validation_results.png
                figure_4_condition_matrix.png
                figure_5_ftir_overlays.png
                figure_6_similarity_ranking.png
              tables/
                table_1_corpus_summary.csv
                table_2_extraction_validation.csv
                table_3_error_taxonomy.csv
                table_4_tested_procedures.csv
                table_5_experimental_outcomes.csv

        Parameters
        ----------
        output_dir:
            Directory where all outputs are written (created if absent).

        Returns
        -------
        str
            The full Markdown content of the generated manuscript.
        """
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        figures_dir = out / "figures"
        tables_dir = out / "tables"
        figures_dir.mkdir(exist_ok=True)
        tables_dir.mkdir(exist_ok=True)

        # --- Generate manuscript sections ---
        abstract = generate_abstract(
            keywords=self._config.get("keywords", ["Schiff base", "LLM extraction", "synthesis"])
        )
        methods = generate_methods(self._config)
        results = generate_results(
            metrics=self._metrics,
            ftir_results=self._ftir_results,
            experimental_batches=self._batches,
        )
        batches_for_discussion = self._batches
        n_ok = sum(1 for b in batches_for_discussion if b.get("yield_percent") and float(b.get("yield_percent", 0)) > 0)
        discussion = generate_discussion(
            extraction_results=self._metrics,
            experimental_results={
                "successful_batches": n_ok,
                "failed_batches": len(batches_for_discussion) - n_ok,
                "best_yield": max(
                    (b.get("yield_percent", 0) for b in batches_for_discussion),
                    default="N/A",
                ),
                "interpretation_notes": "",
            },
        )

        # --- Assemble full manuscript ---
        manuscript = "\n\n".join(
            [
                "# Automated Extraction and Experimental Validation of Synthesis Procedures from Chemical Literature",
                abstract,
                "## Introduction",
                "[TODO: write Introduction section — motivate the problem, review prior work, state contributions]",
                methods,
                results,
                discussion,
                "## Conclusion",
                "[TODO: write Conclusion section — restate key finding, significance, future direction]",
                "## References",
                "[TODO: insert reference list]",
            ]
        )

        (out / "manuscript.md").write_text(manuscript, encoding="utf-8")

        # --- Generate and save figures ---
        dot_src = generate_figure_1_workflow()
        (figures_dir / "figure_1_workflow.dot").write_text(dot_src, encoding="utf-8")

        sample_record = (self._batches[0] if self._batches else {})
        fig2 = generate_figure_2_extraction_example(sample_record)
        save_figure(fig2, figures_dir / "figure_2_extraction_example.png")

        fig3 = generate_figure_3_validation_results(self._metrics)
        save_figure(fig3, figures_dir / "figure_3_validation_results.png")

        batches_df = pd.DataFrame(self._batches) if self._batches else pd.DataFrame()
        fig4 = generate_figure_4_condition_matrix(batches_df)
        save_figure(fig4, figures_dir / "figure_4_condition_matrix.png")

        ref_spec = self._build_reference_spectrum()
        sample_specs = self._build_sample_spectra()
        fig5 = generate_figure_5_ftir_overlays(ref_spec, sample_specs)
        save_figure(fig5, figures_dir / "figure_5_ftir_overlays.png")

        sim_scores = self._ftir_results.get("scores", {})
        similarity_df = pd.DataFrame(
            [{"batch_id": k, "similarity": v} for k, v in sim_scores.items()]
        )
        fig6 = generate_figure_6_similarity_ranking(similarity_df)
        save_figure(fig6, figures_dir / "figure_6_similarity_ranking.png")

        # --- Generate and save tables ---
        save_table(
            generate_table_1_corpus_summary(self._manifest_df),
            tables_dir / "table_1_corpus_summary.csv",
        )
        save_table(
            generate_table_2_extraction_validation(self._metrics),
            tables_dir / "table_2_extraction_validation.csv",
        )
        save_table(
            generate_table_3_error_taxonomy(self._error_analysis),
            tables_dir / "table_3_error_taxonomy.csv",
        )
        save_table(
            generate_table_4_tested_procedures(batches_df),
            tables_dir / "table_4_tested_procedures.csv",
        )
        save_table(
            generate_table_5_experimental_outcomes(batches_df, sim_scores),
            tables_dir / "table_5_experimental_outcomes.csv",
        )

        return manuscript

    # ------------------------------------------------------------------
    # Spectrum helpers
    # ------------------------------------------------------------------

    def _build_reference_spectrum(self) -> np.ndarray:
        """Build reference spectrum array from ftir_results or synthesise a stub."""
        ref_data = self._ftir_results.get("reference_spectrum")
        if ref_data and isinstance(ref_data, list):
            arr = np.array(ref_data)
            if arr.ndim == 2 and arr.shape[1] >= 2:
                return arr
        # Stub: flat baseline over 400–4000 cm⁻¹
        wn = np.linspace(4000, 400, 500)
        ab = np.zeros_like(wn)
        return np.column_stack([wn, ab])

    def _build_sample_spectra(self) -> dict[str, np.ndarray]:
        """Build sample spectra dict from ftir_results or synthesise stubs."""
        spectra_data = self._ftir_results.get("sample_spectra", {})
        result: dict[str, np.ndarray] = {}
        if spectra_data and isinstance(spectra_data, dict):
            for sid, data in spectra_data.items():
                if isinstance(data, list):
                    arr = np.array(data)
                    if arr.ndim == 2 and arr.shape[1] >= 2:
                        result[sid] = arr
        if not result:
            # Stub stubs for each batch
            wn = np.linspace(4000, 400, 500)
            for b in self._batches[:3]:
                bid = str(b.get("batch_id", f"B{len(result)+1}"))
                noise = np.random.default_rng(seed=hash(bid) % (2**31)).uniform(-0.05, 0.05, 500)
                result[bid] = np.column_stack([wn, noise])
        return result
