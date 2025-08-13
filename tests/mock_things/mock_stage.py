"""Testing submodule with mocks StageThings.

These mocks are designed to be inserted as dependencies to provide specific
functionality and return values.

The mocks do not subclass existing Things. Instead, they return predefined
answers to functions.
"""

from collections.abc import Mapping


class MockStageThing:
    """A mock Thing for a stage that imports no code from BaseStage.

    The class needs functionality added to it over time as more complex
    mocking is needed. It imports no code from BaseStage so that coverage
    is not artificially inflated.
    """

    position = {"x": 111, "y": 222, "z": 333}

    def move_absolute(self, **kwargs: Mapping[str, int]):
        """Imitate an absolute move by setting position to incoming kwargs."""
        for axis, pos in kwargs.items():
            if axis in self.position.keys():
                self.position[axis] = pos
