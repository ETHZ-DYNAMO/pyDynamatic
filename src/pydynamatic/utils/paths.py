from dataclasses import dataclass, fields
from pathlib import Path


# - With frozen=True, Python raises an error if we set an attribute
#   of a 'Paths' object after the construction of the 'Paths' object.
@dataclass(frozen=True)
class Paths:
    """The locations on disk of the folders and files that PyDynamatic uses.

    - Each field must be a pathlib.Path.
    - Each field must be an absolute path.
    """

    dynamatic_dir: Path
    src_dir: Path
    output_dir: Path

    # - The @dataclass decorator generates the constructor of 'Paths'.
    # - The generated constructor calls '__post_init__' as the last step.
    def __post_init__(self):
        # - We use fields(self) to get each field that is declared above.
        for field in fields(self):
            value = getattr(self, field.name)
            if not isinstance(value, Path):
                raise TypeError(
                    f"'Paths.{field.name}' must be a pathlib.Path, "
                    f"but 'Paths.{field.name}' is a {type(value).__name__}. "
                    "Each field of 'Paths' must be a location on disk."
                )

            # - A block that runs an executable with 'working_dir'
            #   does not work if a field is a relative path.
            if not value.is_absolute():
                raise ValueError(
                    f"'Paths.{field.name}' must be an absolute path, "
                    f"but 'Paths.{field.name}' is '{value}'."
                )
