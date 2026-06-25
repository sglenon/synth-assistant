"""Tests for the manuscript generation infrastructure."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

matplotlib.use("Agg")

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
from chemxai_literature.manuscript.orchestrator import ManuscriptGenerator
from chemxai_literature.manuscript.reproducibility import (
    ReleaseManifest,
    create_release_manifest,
)
from chemxai_literature.manuscript.tables import (
    generate_table_1_corpus_summary,
    generate_table_2_extraction_validation,
    generate_table_3_error_taxonomy,
    generate_table_4_tested_procedures,
    generate_table_5_experimental_outcomes,
    save_table,
)


class TestGenerateMethods:
    def test_returns_str(self) -> None:
        result = generate_methods({})
        assert isinstance(result, str)

    def test_contains_methods_heading(self) -> None:
        result = generate_methods({"code_version": "v1.0", "model_name": "gpt-4o"})
        assert "## Methods" in result

    def test_interpolates_config_values(self) -> None:
        result = generate_methods(
            {
                "code_version": "v2.3.1",
                "model_name": "gpt-4o-mini",
                "model_version": "2024-07",
                "validation_sample_size": 120,
            }
        )
        assert "v2.3.1" in result
        assert "gpt-4o-mini" in result
        assert "120" in result

    def test_ftir_preprocessing_defaults(self) -> None:
        result = generate_methods({})
        assert "FTIR" in result
        assert "Savitzky-Golay" in result


class TestGenerateResults:
    def test_returns_str(self) -> None:
        result = generate_results(metrics={}, ftir_results={}, experimental_batches=[])
        assert isinstance(result, str)

    def test_contains_results_heading(self) -> None:
        result = generate_results(metrics={}, ftir_results={}, experimental_batches=[])
        assert "## Results" in result

    def test_interpolates_accuracy(self) -> None:
        result = generate_results(
            metrics={"accuracy": 0.92, "sample_size": 50},
            ftir_results={},
            experimental_batches=[],
        )
        assert "92.0%" in result
        assert "50" in result

    def test_batch_ids_included(self) -> None:
        batches = [{"batch_id": "B-01"}, {"batch_id": "B-02"}]
        result = generate_results(metrics={}, ftir_results={}, experimental_batches=batches)
        assert "B-01" in result
        assert "B-02" in result

    def test_ftir_mean_included(self) -> None:
        result = generate_results(
            metrics={},
            ftir_results={"mean_similarity": 0.876, "best_match": "B-01", "worst_match": "B-03"},
            experimental_batches=[],
        )
        assert "0.876" in result
        assert "B-01" in result


class TestGenerateDiscussion:
    def test_returns_str(self) -> None:
        result = generate_discussion({}, {})
        assert isinstance(result, str)

    def test_contains_discussion_heading(self) -> None:
        result = generate_discussion({}, {})
        assert "## Discussion" in result

    def test_interpolates_batch_counts(self) -> None:
        result = generate_discussion(
            {"accuracy": 0.85},
            {"successful_batches": 4, "failed_batches": 1},
        )
        # successful_batches (4) and total (5) appear in the Results section
        assert "4" in result
        assert "5" in result

    def test_todo_placeholders_present(self) -> None:
        result = generate_discussion({}, {})
        assert "TODO" in result


class TestGenerateAbstract:
    def test_returns_str(self) -> None:
        result = generate_abstract([])
        assert isinstance(result, str)

    def test_contains_abstract_heading(self) -> None:
        result = generate_abstract(["Schiff base", "LLM"])
        assert "## Abstract" in result

    def test_keywords_included(self) -> None:
        kw = ["Schiff base", "FTIR", "LLM extraction"]
        result = generate_abstract(kw)
        assert "Schiff base" in result
        assert "FTIR" in result
        assert "LLM extraction" in result

    def test_empty_keywords_fallback(self) -> None:
        result = generate_abstract([])
        assert "TODO" in result


# ---------------------------------------------------------------------------
# figures.py
# ---------------------------------------------------------------------------


class TestFigure1Workflow:
    def test_returns_str(self) -> None:
        result = generate_figure_1_workflow()
        assert isinstance(result, str)

    def test_contains_graphviz_markers(self) -> None:
        result = generate_figure_1_workflow()
        assert "digraph" in result
        assert "rankdir" in result


class TestFigure2ExtractionExample:
    def test_returns_figure(self) -> None:
        fig = generate_figure_2_extraction_example({
            "compound": "L1",
            "quote": "Refluxed in ethanol for 4h.",
            "page": 3,
            "extracted_fields": {"solvent": "ethanol", "time": "4h"},
        })
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_empty_record_no_crash(self) -> None:
        fig = generate_figure_2_extraction_example({})
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestFigure3ValidationResults:
    def test_returns_figure(self) -> None:
        metrics = {
            "field_accuracy": {"solvent": 0.9, "temperature": 0.85},
            "field_hallucination": {"solvent": 0.02, "temperature": 0.05},
            "field_omission": {"solvent": 0.08, "temperature": 0.1},
        }
        fig = generate_figure_3_validation_results(metrics)
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_empty_metrics_no_crash(self) -> None:
        fig = generate_figure_3_validation_results({})
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestFigure4ConditionMatrix:
    def test_returns_figure(self) -> None:
        df = pd.DataFrame({
            "compound": ["L1", "L2", "L3"],
            "solvent": ["ethanol", "methanol", "DMF"],
            "temperature": ["reflux", "80°C", "rt"],
            "time": ["4h", "6h", "12h"],
            "yield_percent": [78, 65, 45],
        })
        fig = generate_figure_4_condition_matrix(df)
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_empty_df_no_crash(self) -> None:
        fig = generate_figure_4_condition_matrix(pd.DataFrame())
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestFigure5FtirOverlays:
    def _make_spec(self, seed: int = 0) -> np.ndarray:
        wn = np.linspace(4000, 400, 200)
        rng = np.random.default_rng(seed)
        ab = rng.uniform(0, 1, 200)
        return np.column_stack([wn, ab])

    def test_returns_figure(self) -> None:
        ref = self._make_spec(0)
        samples = {"B01": self._make_spec(1), "B02": self._make_spec(2)}
        fig = generate_figure_5_ftir_overlays(ref, samples)
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_empty_samples_no_crash(self) -> None:
        ref = self._make_spec(0)
        fig = generate_figure_5_ftir_overlays(ref, {})
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestFigure6SimilarityRanking:
    def test_returns_figure(self) -> None:
        df = pd.DataFrame({
            "batch_id": ["B01", "B02", "B03"],
            "similarity": [0.92, 0.75, 0.60],
        })
        fig = generate_figure_6_similarity_ranking(df)
        assert isinstance(fig, plt.Figure)
        plt.close(fig)

    def test_empty_df_no_crash(self) -> None:
        fig = generate_figure_6_similarity_ranking(pd.DataFrame())
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestSaveFigure:
    def test_writes_png(self, tmp_path: Path) -> None:
        fig, ax = plt.subplots()
        ax.plot([1, 2], [3, 4])
        dest = save_figure(fig, tmp_path / "test.png")
        assert dest.exists()
        assert dest.suffix == ".png"


# ---------------------------------------------------------------------------
# tables.py
# ---------------------------------------------------------------------------


class TestTable1CorpusSummary:
    def test_returns_dataframe(self) -> None:
        df = pd.DataFrame({
            "paper_id": ["p1", "p2"],
            "procedure_count": [3, 5],
            "has_rationale": [True, False],
        })
        result = generate_table_1_corpus_summary(df)
        assert isinstance(result, pd.DataFrame)

    def test_columns_correct(self) -> None:
        df = pd.DataFrame({
            "paper_id": ["p1"],
            "procedure_count": [2],
            "has_rationale": [True],
        })
        result = generate_table_1_corpus_summary(df)
        assert "Metric" in result.columns
        assert "Value" in result.columns

    def test_empty_input_returns_empty(self) -> None:
        result = generate_table_1_corpus_summary(pd.DataFrame())
        assert isinstance(result, pd.DataFrame)


class TestTable2ExtractionValidation:
    def test_returns_dataframe(self) -> None:
        metrics = {
            "field_accuracy": {"solvent": 0.9, "temperature": 0.8},
            "field_hallucination": {"solvent": 0.05, "temperature": 0.1},
            "field_omission": {"solvent": 0.05, "temperature": 0.1},
            "critical_fields": ["solvent"],
        }
        result = generate_table_2_extraction_validation(metrics)
        assert isinstance(result, pd.DataFrame)

    def test_critical_flag_set(self) -> None:
        metrics = {
            "field_accuracy": {"solvent": 0.9},
            "field_hallucination": {"solvent": 0.05},
            "field_omission": {"solvent": 0.05},
            "critical_fields": ["solvent"],
        }
        result = generate_table_2_extraction_validation(metrics)
        assert result.loc[result["Field"] == "solvent", "Critical"].iloc[0] == "Yes"

    def test_empty_metrics_returns_empty(self) -> None:
        result = generate_table_2_extraction_validation({})
        assert isinstance(result, pd.DataFrame)


class TestTable3ErrorTaxonomy:
    def test_returns_dataframe(self) -> None:
        analysis = {
            "categories": [
                {"category": "Hallucination", "description": "Value not in text", "count": 10},
                {"category": "Omission", "description": "Missing value", "count": 5},
            ]
        }
        result = generate_table_3_error_taxonomy(analysis)
        assert isinstance(result, pd.DataFrame)

    def test_sorted_by_count(self) -> None:
        analysis = {
            "categories": [
                {"category": "A", "description": "desc A", "count": 2},
                {"category": "B", "description": "desc B", "count": 10},
            ]
        }
        result = generate_table_3_error_taxonomy(analysis)
        assert result.iloc[0]["Category"] == "B"

    def test_empty_returns_empty(self) -> None:
        result = generate_table_3_error_taxonomy({})
        assert isinstance(result, pd.DataFrame)


class TestTable4TestedProcedures:
    def test_returns_dataframe(self) -> None:
        df = pd.DataFrame({
            "batch_id": ["B01", "B02"],
            "compound": ["L1", "L2"],
            "solvent": ["ethanol", "DMF"],
            "temperature": ["reflux", "80°C"],
            "time": ["4h", "6h"],
        })
        result = generate_table_4_tested_procedures(df)
        assert isinstance(result, pd.DataFrame)

    def test_renames_columns(self) -> None:
        df = pd.DataFrame({"batch_id": ["B01"], "compound": ["L1"], "solvent": ["EtOH"]})
        result = generate_table_4_tested_procedures(df)
        assert "Batch ID" in result.columns
        assert "Compound" in result.columns

    def test_empty_input(self) -> None:
        result = generate_table_4_tested_procedures(pd.DataFrame())
        assert isinstance(result, pd.DataFrame)


class TestTable5ExperimentalOutcomes:
    def test_returns_dataframe(self) -> None:
        batches = pd.DataFrame({
            "batch_id": ["B01", "B02"],
            "appearance": ["yellow powder", "brown solid"],
            "yield_percent": [78, 45],
        })
        scores = {"B01": 0.93, "B02": 0.65}
        result = generate_table_5_experimental_outcomes(batches, scores)
        assert isinstance(result, pd.DataFrame)

    def test_columns_correct(self) -> None:
        batches = pd.DataFrame({
            "batch_id": ["B01"],
            "appearance": ["yellow"],
            "yield_percent": [70],
        })
        result = generate_table_5_experimental_outcomes(batches, {"B01": 0.9})
        for col in ["Batch ID", "Appearance", "Yield (%)", "FTIR Similarity", "Interpretation"]:
            assert col in result.columns

    def test_interpretation_excellent(self) -> None:
        batches = pd.DataFrame({"batch_id": ["B01"], "appearance": ["ok"], "yield_percent": [80]})
        result = generate_table_5_experimental_outcomes(batches, {"B01": 0.97})
        assert result.iloc[0]["Interpretation"] == "Excellent match"

    def test_missing_score_shows_dash(self) -> None:
        batches = pd.DataFrame({"batch_id": ["B01"], "appearance": ["ok"], "yield_percent": [80]})
        result = generate_table_5_experimental_outcomes(batches, {})
        assert result.iloc[0]["FTIR Similarity"] == "—"

    def test_empty_batches_returns_empty(self) -> None:
        result = generate_table_5_experimental_outcomes(pd.DataFrame(), {})
        assert isinstance(result, pd.DataFrame)


class TestSaveTable:
    def test_writes_csv(self, tmp_path: Path) -> None:
        df = pd.DataFrame({"A": [1, 2], "B": [3, 4]})
        dest = save_table(df, tmp_path / "test.csv")
        assert dest.exists()
        loaded = pd.read_csv(dest)
        assert list(loaded.columns) == ["A", "B"]


# ---------------------------------------------------------------------------
# orchestrator.py
# ---------------------------------------------------------------------------


class TestManuscriptGenerator:
    def test_generate_creates_manuscript_md(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        manuscript = gen.generate_manuscript(tmp_path)
        assert (tmp_path / "manuscript.md").exists()
        assert isinstance(manuscript, str)
        assert len(manuscript) > 100

    def test_generate_creates_figures_dir(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        gen.generate_manuscript(tmp_path)
        assert (tmp_path / "figures").is_dir()

    def test_generate_creates_tables_dir(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        gen.generate_manuscript(tmp_path)
        assert (tmp_path / "tables").is_dir()

    def test_generate_writes_all_figures(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        gen.generate_manuscript(tmp_path)
        figs = list((tmp_path / "figures").iterdir())
        # At least 5 PNG + 1 DOT file expected
        assert len(figs) >= 6

    def test_generate_writes_all_tables(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        gen.generate_manuscript(tmp_path)
        tables = list((tmp_path / "tables").glob("*.csv"))
        assert len(tables) == 5

    def test_generate_with_metrics_json(self, tmp_path: Path) -> None:
        metrics = {
            "accuracy": 0.91,
            "hallucination_rate": 0.03,
            "omission_rate": 0.06,
            "sample_size": 80,
            "field_accuracy": {"solvent": 0.95, "temperature": 0.87},
            "field_hallucination": {"solvent": 0.01, "temperature": 0.05},
            "field_omission": {"solvent": 0.04, "temperature": 0.08},
            "critical_fields": ["solvent", "temperature"],
        }
        mpath = tmp_path / "metrics.json"
        mpath.write_text(json.dumps(metrics), encoding="utf-8")

        gen = ManuscriptGenerator(metrics_path=mpath)
        manuscript = gen.generate_manuscript(tmp_path / "out")
        assert "91.0%" in manuscript

    def test_generate_with_manifest_csv(self, tmp_path: Path) -> None:
        manifest = pd.DataFrame(
            {
                "paper_id": ["p1", "p2"],
                "source_file": ["p1.pdf", "p2.pdf"],
                "inclusion_status": ["pending", "included"],
            }
        )
        manifest_path = tmp_path / "manifest.csv"
        manifest.to_csv(manifest_path, index=False)

        gen = ManuscriptGenerator(manifest_path=manifest_path)
        gen.generate_manuscript(tmp_path / "out")

        table = pd.read_csv(tmp_path / "out" / "tables" / "table_1_corpus_summary.csv")
        total = table.loc[table["Metric"] == "Total papers ingested", "Value"].iloc[0]
        assert total == 2

    def test_generate_markdown_structure(self, tmp_path: Path) -> None:
        gen = ManuscriptGenerator()
        manuscript = gen.generate_manuscript(tmp_path)
        assert "## Methods" in manuscript
        assert "## Results" in manuscript
        assert "## Discussion" in manuscript
        assert "## Abstract" in manuscript


# ---------------------------------------------------------------------------
# reproducibility.py
# ---------------------------------------------------------------------------


class TestReleaseManifest:
    def test_instantiation(self) -> None:
        m = ReleaseManifest(code_release_tag="v1.0.0")
        assert m.code_release_tag == "v1.0.0"
        assert m.checksums == {}

    def test_all_fields(self) -> None:
        m = ReleaseManifest(
            code_release_tag="v2.0.0",
            data_files={"corpus": "data/corpus.json"},
            script_versions={"chemxai_literature": "0.1.0"},
            frozen_outputs={"metrics": "output/metrics.json"},
            reproducibility_checklist=["Item 1", "Item 2"],
            checksums={"data/corpus.json": "abc123"},
        )
        assert len(m.reproducibility_checklist) == 2
        assert m.checksums["data/corpus.json"] == "abc123"


class TestCreateReleaseManifest:
    def test_returns_dict(self) -> None:
        result = create_release_manifest({"code_release_tag": "v1.0.0"})
        assert isinstance(result, dict)

    def test_tag_preserved(self) -> None:
        result = create_release_manifest({"code_release_tag": "v1.2.3"})
        assert result["code_release_tag"] == "v1.2.3"

    def test_missing_tag_raises(self) -> None:
        with pytest.raises(ValueError, match="code_release_tag"):
            create_release_manifest({})

    def test_default_checklist_populated(self) -> None:
        result = create_release_manifest({"code_release_tag": "v1.0.0"})
        assert len(result["reproducibility_checklist"]) > 0

    def test_custom_checklist_preserved(self) -> None:
        result = create_release_manifest(
            {
                "code_release_tag": "v1.0.0",
                "reproducibility_checklist": ["Custom item A", "Custom item B"],
            }
        )
        assert "Custom item A" in result["reproducibility_checklist"]

    def test_checksums_empty_when_no_files_exist(self) -> None:
        result = create_release_manifest(
            {
                "code_release_tag": "v1.0.0",
                "data_files": {"corpus": "/nonexistent/path.json"},
            }
        )
        assert result["checksums"] == {}

    def test_checksum_computed_for_existing_file(self, tmp_path: Path) -> None:
        fpath = tmp_path / "data.json"
        fpath.write_text('{"key": "value"}', encoding="utf-8")
        result = create_release_manifest(
            {
                "code_release_tag": "v1.0.0",
                "data_files": {"corpus": str(fpath)},
            }
        )
        assert str(fpath) in result["checksums"]
        assert len(result["checksums"][str(fpath)]) == 64  # SHA-256 hex

    def test_script_versions_preserved(self) -> None:
        result = create_release_manifest(
            {
                "code_release_tag": "v1.0.0",
                "script_versions": {"chemxai_literature": "0.1.0"},
            }
        )
        assert result["script_versions"]["chemxai_literature"] == "0.1.0"
