from chemxai_literature.schemas.synthesis import SynthesisParameterOutput
from chemxai_literature.schemas.synthesis import Reagent


def test_mutable_defaults_are_isolated():
    first = SynthesisParameterOutput()
    second = SynthesisParameterOutput()

    first.starting_materials.append(Reagent(name="2-aminophenol"))

    assert [reagent.name for reagent in first.starting_materials] == ["2-aminophenol"]
    assert second.starting_materials == []
