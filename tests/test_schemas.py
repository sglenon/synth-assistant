from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


def test_mutable_defaults_are_isolated():
    first = SynthesisParameterOutput()
    second = SynthesisParameterOutput()

    first.metal_screening.append("Cu(II)")

    assert first.metal_screening == ["Cu(II)"]
    assert second.metal_screening == []
