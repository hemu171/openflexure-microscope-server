"""Testing submodule with mock Autofocus Things.

These mocks are designed to be inserted as dependencies to provide specific
functionality and return values.

The mocks do not subclass Things. Instead, they return predefined
answers to functions.
"""

from typing import Type


class MockStackParams:
    """A class for holding for stack parameters, and returning computed ones."""

    def __init__(
        self,
        *,
        stack_dz: int,
        images_to_save: int,
        min_images_to_test: int,
        autofocus_dz: int,
        images_dir: str,
        save_resolution: tuple[int, int],
        logger,
    ) -> None:
        """Initialise the parameters. All arguments are keyword only.

        :param stack_dz: The number of motor steps between images
        :param images_to_save: The number of images to save to disk
        :param min_images_to_test: The minimum number of images in the stack before,
            the stack is evaluated for focus. As more images are captured evaluation
            of the focus is always evaluated with the same number of images. i.e. if
            ``min_images_to_test=9``, then 9 images are captured, if the stack is not
            well focused, a 10th image is captured and images 2 to 10 are evaluated
            for focus
        :param autofocus_dz: The number of steps in a full autofocus (when required)
        :param images_dir: The directory to save images to disk
        :param save_resolution: The resolution to save the captures to disk with
        :param logger: A logger passed from the calling Thing
        """
        if min_images_to_test < 3:
            logger.warning(
                "Can't test for focus with fewer than 3 images. Running scan with test images = 3"
            )
            min_images_to_test = 3
        elif min_images_to_test > 9:
            logger.warning(
                "Testing with more than 9 images is likely to focus on the cover slip, or strike the sample. Running scan with test images = 9"
            )
            min_images_to_test = 9
        if min_images_to_test < images_to_save:
            raise ValueError("Can't save more images than the minimum number tested")
        if min_images_to_test % 2 == 0 or min_images_to_test <= 0:
            raise ValueError(
                "Minimum number of images to test should be positive and odd"
            )
        if images_to_save % 2 == 0 or images_to_save <= 0:
            raise ValueError("Images to save must be positive and odd")

        self.stack_dz = stack_dz
        self.images_to_save = images_to_save
        self.min_images_to_test = min_images_to_test
        self.autofocus_dz = autofocus_dz
        self.images_dir = images_dir
        self.save_resolution = save_resolution


class MockAutoFocusThing:
    """A mock autofocus Thing that imports no code from AutofocusThing.

    The class needs functionality added to it over time as more complex
    mocking is needed. It imports no code from AutofocusThing so that coverage
    is not artificially inflated.
    """

    stack_dz = 50
    stack_images_to_save = 1
    stack_min_images_to_test = 9

    # Counter for checking functions were called
    mock_call_count = {"looping_autofocus": 0, "set_stack_params": 0}

    def looping_autofocus(self, dz: int = 2000, start: str = "centre") -> None:  # noqa: ARG002
        """Mock autofocus with no return."""
        self.mock_call_count["looping_autofocus"] += 1

    def set_stack_params(
        self,
        images_dir: str,
        autofocus_dz: int,
        save_resolution: tuple[int, int],
        logger,
    ) -> Type[MockStackParams]:
        """Set up the parameters used for all stacks in a scan.

        :param images_dir: the folder to save all images
        :param autofocus_dz: the range to autofocus over if a stack fails
        :param save_resolution: The resolution to save the captures to disk with
        :param logger: A logger passed from the calling Thing

        :returns: A StackParams object with the required parameters.
        """
        self.mock_call_count["set_stack_params"] += 1
        return MockStackParams(
            stack_dz=self.stack_dz,
            images_to_save=self.stack_images_to_save,
            min_images_to_test=self.stack_min_images_to_test,
            autofocus_dz=autofocus_dz,
            images_dir=images_dir,
            save_resolution=save_resolution,
            logger=logger,
        )
