"""Tests for the chemxai_literature.spectra package."""

from pathlib import Path

import numpy as np
import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
FIXTURE_DIR = Path(__file__).parent / "fixtures" / "spectra"
REFERENCE_CSV = FIXTURE_DIR / "reference.csv"
HIGH_SIM_CSV = FIXTURE_DIR / "high_similarity_sample.csv"
LOW_SIM_CSV = FIXTURE_DIR / "low_similarity_sample.csv"
STARTING_MATERIAL_CSV = FIXTURE_DIR / "starting_material.csv"


# ===========================================================================
# ftir_loader
# ===========================================================================

class TestLoadSpectrum:
    def test_load_reference(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum

        wn, ab = load_spectrum(REFERENCE_CSV)
        assert wn.ndim == 1
        assert ab.ndim == 1
        assert len(wn) == len(ab)
        assert len(wn) > 100

    def test_wavenumbers_sorted_ascending(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum

        wn, _ = load_spectrum(REFERENCE_CSV)
        assert np.all(np.diff(wn) >= 0), "Wavenumbers must be sorted ascending."

    def test_missing_file_raises(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum

        with pytest.raises(FileNotFoundError):
            load_spectrum(FIXTURE_DIR / "nonexistent_spectrum.csv")

    def test_load_batch(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum_batch

        spectra = load_spectrum_batch(FIXTURE_DIR)
        assert len(spectra) >= 4
        for name, (wn, ab) in spectra.items():
            assert len(wn) == len(ab), f"Length mismatch for {name}"


# ===========================================================================
# similarity
# ===========================================================================

class TestCosineSimilarity:
    def test_identical_spectra_returns_one(self):
        from chemxai_literature.spectra.similarity import cosine_similarity

        s = np.array([0.1, 0.5, 0.9, 0.3, 0.7], dtype=float)
        assert cosine_similarity(s, s) == pytest.approx(1.0, abs=1e-9)

    def test_orthogonal_spectra_returns_zero(self):
        from chemxai_literature.spectra.similarity import cosine_similarity

        # Alternating zeros — dot product = 0
        s1 = np.array([1.0, 0.0, 1.0, 0.0, 1.0])
        s2 = np.array([0.0, 1.0, 0.0, 1.0, 0.0])
        assert cosine_similarity(s1, s2) == pytest.approx(0.0, abs=1e-9)

    def test_similarity_in_unit_interval(self):
        from chemxai_literature.spectra.similarity import cosine_similarity

        rng = np.random.default_rng(0)
        for _ in range(20):
            a = np.abs(rng.standard_normal(200))
            b = np.abs(rng.standard_normal(200))
            val = cosine_similarity(a, b)
            assert 0.0 <= val <= 1.0

    def test_shape_mismatch_raises(self):
        from chemxai_literature.spectra.similarity import cosine_similarity

        with pytest.raises(ValueError, match="shapes differ"):
            cosine_similarity(np.ones(10), np.ones(11))

    def test_high_similarity_sample_above_threshold(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum
        from chemxai_literature.spectra.similarity import cosine_similarity

        config = {"baseline_method": "polynomial", "norm_method": "minmax",
                  "wavenumber_range": (400, 4000), "grid_resolution": 2.0}

        _, ref_ab = preprocess_spectrum(*load_spectrum(REFERENCE_CSV), config)
        _, hi_ab = preprocess_spectrum(*load_spectrum(HIGH_SIM_CSV), config)
        score = cosine_similarity(ref_ab, hi_ab)
        assert score >= 0.90, f"Expected high similarity >= 0.90, got {score:.4f}"

    def test_low_similarity_sample_below_threshold(self):
        from chemxai_literature.spectra.ftir_loader import load_spectrum
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum
        from chemxai_literature.spectra.similarity import cosine_similarity

        config = {"baseline_method": "polynomial", "norm_method": "minmax",
                  "wavenumber_range": (400, 4000), "grid_resolution": 2.0}

        _, ref_ab = preprocess_spectrum(*load_spectrum(REFERENCE_CSV), config)
        _, lo_ab = preprocess_spectrum(*load_spectrum(LOW_SIM_CSV), config)
        score = cosine_similarity(ref_ab, lo_ab)
        assert score < 0.50, f"Expected low similarity < 0.50, got {score:.4f}"


class TestPearsonCorrelation:
    def test_identical_returns_one(self):
        from chemxai_literature.spectra.similarity import pearson_correlation

        s = np.array([0.1, 0.5, 0.3, 0.9, 0.2])
        assert pearson_correlation(s, s) == pytest.approx(1.0, abs=1e-9)

    def test_perfectly_anti_correlated(self):
        from chemxai_literature.spectra.similarity import pearson_correlation

        s = np.array([0.1, 0.5, 0.3, 0.9])
        assert pearson_correlation(s, -s) == pytest.approx(-1.0, abs=1e-9)

    def test_shape_mismatch_raises(self):
        from chemxai_literature.spectra.similarity import pearson_correlation

        with pytest.raises(ValueError):
            pearson_correlation(np.ones(5), np.ones(6))


class TestMAD:
    def test_identical_spectra_zero(self):
        from chemxai_literature.spectra.similarity import mean_absolute_difference

        s = np.array([1.0, 2.0, 3.0])
        assert mean_absolute_difference(s, s) == pytest.approx(0.0, abs=1e-12)

    def test_known_value(self):
        from chemxai_literature.spectra.similarity import mean_absolute_difference

        s1 = np.array([1.0, 2.0, 3.0])
        s2 = np.array([2.0, 2.0, 2.0])
        # |1-2| + |2-2| + |3-2| = 1+0+1 = 2, mean = 2/3
        assert mean_absolute_difference(s1, s2) == pytest.approx(2 / 3, rel=1e-6)


class TestCompareToReference:
    def test_returns_all_sample_keys(self):
        from chemxai_literature.spectra.similarity import compare_to_reference

        ref = np.array([0.1, 0.5, 0.9, 0.3])
        samples = {"a": ref.copy(), "b": np.array([0.2, 0.4, 0.8, 0.5])}
        result = compare_to_reference(ref, samples)
        assert set(result.keys()) == {"a", "b"}

    def test_result_structure(self):
        from chemxai_literature.spectra.similarity import compare_to_reference

        ref = np.abs(np.random.default_rng(1).standard_normal(50))
        sample = np.abs(np.random.default_rng(2).standard_normal(50))
        result = compare_to_reference(ref, {"s1": sample})["s1"]
        assert "cosine" in result
        assert "pearson" in result
        assert "mad" in result
        assert "interpretation" in result
        assert isinstance(result["interpretation"], str)


# ===========================================================================
# preprocessing
# ===========================================================================

class TestBaselineCorrection:
    def test_als_reduces_offset(self):
        from chemxai_literature.spectra.preprocessing import baseline_correction

        # Spectrum with a large linear baseline
        wn = np.linspace(0, 1, 500)
        peak = np.exp(-0.5 * ((wn - 0.5) / 0.05) ** 2)
        baseline_trend = 2.0 * wn  # large drift
        spectrum = peak + baseline_trend

        corrected = baseline_correction(spectrum, method="als")
        # Mean of corrected should be much closer to zero than original
        assert abs(corrected.mean()) < abs(spectrum.mean()), (
            "ALS correction should reduce baseline offset."
        )

    def test_polynomial_reduces_offset(self):
        from chemxai_literature.spectra.preprocessing import baseline_correction

        x = np.linspace(0, 1, 300)
        spectrum = 0.1 * np.ones(300) + 3.0 * x  # strong linear drift
        corrected = baseline_correction(spectrum, method="polynomial", poly_order=1)
        assert corrected.std() < spectrum.std(), "Polynomial correction should flatten spectrum."

    def test_unknown_method_raises(self):
        from chemxai_literature.spectra.preprocessing import baseline_correction

        with pytest.raises(ValueError, match="Unknown baseline"):
            baseline_correction(np.ones(10), method="unknown")


class TestNormalizeSpectrum:
    def test_minmax_range(self):
        from chemxai_literature.spectra.preprocessing import normalize_spectrum

        s = np.array([1.0, 3.0, 2.0, 5.0, 0.5])
        out = normalize_spectrum(s, method="minmax")
        assert out.min() == pytest.approx(0.0, abs=1e-9)
        assert out.max() == pytest.approx(1.0, abs=1e-9)

    def test_l2_unit_norm(self):
        from chemxai_literature.spectra.preprocessing import normalize_spectrum

        s = np.array([3.0, 4.0])
        out = normalize_spectrum(s, method="l2")
        assert np.linalg.norm(out) == pytest.approx(1.0, abs=1e-9)

    def test_constant_spectrum_raises_minmax(self):
        from chemxai_literature.spectra.preprocessing import normalize_spectrum

        with pytest.raises(ValueError, match="constant"):
            normalize_spectrum(np.ones(10), method="minmax")

    def test_unknown_method_raises(self):
        from chemxai_literature.spectra.preprocessing import normalize_spectrum

        with pytest.raises(ValueError, match="Unknown normalization"):
            normalize_spectrum(np.ones(10), method="bad_method")


class TestInterpolateToGrid:
    def test_output_length_matches_grid(self):
        from chemxai_literature.spectra.preprocessing import interpolate_to_grid

        wn = np.linspace(400, 4000, 100)
        ab = np.sin(wn / 500)
        grid = np.arange(500, 3500, 5, dtype=float)
        out = interpolate_to_grid(wn, ab, grid)
        assert len(out) == len(grid)

    def test_identity_on_same_grid(self):
        from chemxai_literature.spectra.preprocessing import interpolate_to_grid

        wn = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        ab = np.array([0.1, 0.4, 0.9, 0.5, 0.2])
        out = interpolate_to_grid(wn, ab, wn)
        np.testing.assert_allclose(out, ab, atol=1e-10)

    def test_length_mismatch_raises(self):
        from chemxai_literature.spectra.preprocessing import interpolate_to_grid

        with pytest.raises(ValueError, match="length"):
            interpolate_to_grid(np.ones(5), np.ones(6), np.ones(3))


class TestPreprocessSpectrum:
    def _default_config(self):
        return {
            "baseline_method": "polynomial",
            "norm_method": "minmax",
            "wavenumber_range": (1000, 3500),
            "grid_resolution": 4.0,
        }

    def test_output_grid_length(self):
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum

        wn = np.arange(400.0, 4001.0, 1.0)
        ab = np.random.default_rng(5).standard_normal(len(wn)) * 0.1 + 0.5
        config = self._default_config()
        grid, out = preprocess_spectrum(wn, ab, config)
        expected_len = len(np.arange(1000, 3501, 4))
        assert len(grid) == expected_len
        assert len(out) == expected_len

    def test_deterministic(self):
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum

        wn = np.arange(400.0, 4001.0, 1.0)
        ab = np.sin(wn / 800) + 0.1
        config = self._default_config()
        grid1, out1 = preprocess_spectrum(wn, ab, config)
        grid2, out2 = preprocess_spectrum(wn, ab, config)
        np.testing.assert_array_equal(grid1, grid2)
        np.testing.assert_array_equal(out1, out2)

    def test_output_normalized_to_unit_interval(self):
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum

        wn = np.arange(400.0, 4001.0, 2.0)
        ab = np.abs(np.random.default_rng(8).standard_normal(len(wn))) + 0.1
        config = {
            "baseline_method": "polynomial",
            "norm_method": "minmax",
            "wavenumber_range": (500, 3500),
            "grid_resolution": 5.0,
        }
        _, out = preprocess_spectrum(wn, ab, config)
        assert out.min() >= -1e-9
        assert out.max() <= 1.0 + 1e-9

    def test_round_trip_on_fixture(self):
        """Preprocessing pipeline produces deterministic output on fixture file."""
        from chemxai_literature.spectra.ftir_loader import load_spectrum
        from chemxai_literature.spectra.preprocessing import preprocess_spectrum

        config = self._default_config()
        wn, ab = load_spectrum(REFERENCE_CSV)
        grid1, out1 = preprocess_spectrum(wn, ab, config)
        grid2, out2 = preprocess_spectrum(wn, ab, config)
        np.testing.assert_array_equal(grid1, grid2)
        np.testing.assert_array_equal(out1, out2)


# ===========================================================================
# peak_detection
# ===========================================================================

class TestDetectPeaks:
    def _make_synthetic(self):
        """Return a synthetic spectrum with known peaks at 1640 and 2950 cm⁻¹."""
        wn = np.arange(400.0, 4001.0, 1.0)
        ab = np.zeros_like(wn)
        ab += 0.9 * np.exp(-0.5 * ((wn - 1640) / 8) ** 2)
        ab += 0.6 * np.exp(-0.5 * ((wn - 2950) / 12) ** 2)
        return wn, ab

    def test_finds_known_peaks(self):
        from chemxai_literature.spectra.peak_detection import detect_peaks

        wn, ab = self._make_synthetic()
        peaks = detect_peaks(ab, wn, prominence_threshold=0.1)
        detected_wns = [p[0] for p in peaks]
        assert any(abs(w - 1640) <= 5 for w in detected_wns), (
            f"Peak near 1640 not found. Detected: {detected_wns}"
        )
        assert any(abs(w - 2950) <= 10 for w in detected_wns), (
            f"Peak near 2950 not found. Detected: {detected_wns}"
        )

    def test_returns_sorted_by_wavenumber(self):
        from chemxai_literature.spectra.peak_detection import detect_peaks

        wn, ab = self._make_synthetic()
        peaks = detect_peaks(ab, wn, prominence_threshold=0.05)
        wns = [p[0] for p in peaks]
        assert wns == sorted(wns)

    def test_length_mismatch_raises(self):
        from chemxai_literature.spectra.peak_detection import detect_peaks

        with pytest.raises(ValueError, match="length"):
            detect_peaks(np.ones(10), np.ones(11))

    def test_high_prominence_threshold_finds_fewer_peaks(self):
        from chemxai_literature.spectra.peak_detection import detect_peaks

        wn, ab = self._make_synthetic()
        peaks_low = detect_peaks(ab, wn, prominence_threshold=0.01)
        peaks_high = detect_peaks(ab, wn, prominence_threshold=0.5)
        assert len(peaks_low) >= len(peaks_high)


class TestIdentifyDiagnosticPeaks:
    def test_finds_imine_peak(self):
        from chemxai_literature.spectra.peak_detection import identify_diagnostic_peaks

        wn = np.arange(400.0, 4001.0, 1.0)
        ab = np.zeros_like(wn)
        ab += 0.9 * np.exp(-0.5 * ((wn - 1645) / 8) ** 2)  # imine at 1645

        result = identify_diagnostic_peaks(ab, wn, expected_ranges={})
        assert result["imine"]["match_status"] == "found"
        assert abs(result["imine"]["wavenumber"] - 1645) <= 10

    def test_not_found_when_peak_absent(self):
        from chemxai_literature.spectra.peak_detection import identify_diagnostic_peaks

        wn = np.arange(400.0, 4001.0, 1.0)
        # No peaks in imine region (1620-1670)
        ab = np.zeros_like(wn)
        ab += 0.9 * np.exp(-0.5 * ((wn - 2950) / 8) ** 2)  # aliphatic C-H only

        result = identify_diagnostic_peaks(ab, wn, expected_ranges={})
        assert result["imine"]["match_status"] == "not_found"
        assert result["imine"]["wavenumber"] is None


# ===========================================================================
# reporting
# ===========================================================================

class TestReporting:
    def _make_sample_comparisons(self):
        return {
            "batch_A": {"cosine": 0.97, "pearson": 0.96, "mad": 0.03,
                        "interpretation": "Very high similarity"},
            "batch_B": {"cosine": 0.45, "pearson": 0.40, "mad": 0.30,
                        "interpretation": "Very low similarity"},
        }

    def test_generate_similarity_report_creates_file(self, tmp_path):
        from chemxai_literature.spectra.reporting import generate_similarity_report

        out = tmp_path / "report.md"
        md = generate_similarity_report(self._make_sample_comparisons(), out)
        assert out.exists()
        assert "batch_A" in md
        assert "batch_B" in md
        assert "Cosine Similarity" in md

    def test_report_ranking_order(self, tmp_path):
        from chemxai_literature.spectra.reporting import generate_similarity_report

        out = tmp_path / "report.md"
        md = generate_similarity_report(self._make_sample_comparisons(), out)
        idx_a = md.index("batch_A")
        idx_b = md.index("batch_B")
        assert idx_a < idx_b, "Higher cosine score should rank first."

    def test_plot_spectra_overlay_creates_png(self, tmp_path):
        from chemxai_literature.spectra.reporting import plot_spectra_overlay

        wn = np.arange(400.0, 2001.0, 4.0)
        ref = np.abs(np.random.default_rng(10).standard_normal(len(wn)))
        samples = {
            "sample_1": np.abs(np.random.default_rng(11).standard_normal(len(wn))),
            "sample_2": np.abs(np.random.default_rng(12).standard_normal(len(wn))),
        }
        out = tmp_path / "overlay.png"
        plot_spectra_overlay(ref, samples, wn, out)
        assert out.exists()
        assert out.stat().st_size > 1000, "PNG file should be non-trivial in size."

    def test_generate_peak_analysis_table_creates_csv(self, tmp_path):
        from chemxai_literature.spectra.reporting import generate_peak_analysis_table

        peak_analyses = {
            "batch_A": {
                "imine": {"wavenumber": 1645.0, "intensity": 0.85, "match_status": "found"},
                "carbonyl": {"wavenumber": None, "intensity": None, "match_status": "not_found"},
            }
        }
        out = tmp_path / "peaks.csv"
        df = generate_peak_analysis_table(peak_analyses, out)
        assert out.exists()
        assert "batch_id" in df.columns
        assert "match_status" in df.columns
        assert len(df) == 2  # two regions for batch_A
