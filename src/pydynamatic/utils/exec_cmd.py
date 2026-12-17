import shlex
import subprocess


def exec_cmd(
    command,
    stdout_file=None,
    stderr_to_stdout_file=False,
    working_dir=None,
):
    """Runs an executable.

    - 'command' is a string.
    - The executable must be written first in 'command',
      and the arguments for the executable must follow.
    - The arguments must be separated by spaces.
    - An argument that has spaces must be placed inside quotes.
      e.g. "cp 'my file.c' out/comp"

    - 'stdout_file' is optional.
    - 'stdout_file' is the path of a file.
    - With 'stdout_file', we direct the standard output
      of the executable to the file at 'stdout_file'.

    - 'stderr_to_stdout_file' is optional, and is False by default.
    - 'stderr_to_stdout_file' is only used together with 'stdout_file'.
    - With stderr_to_stdout_file=True, we also direct the error output
      of the executable to the file at 'stdout_file'.

    - 'working_dir' is optional.
    - 'working_dir' is the path of a folder.
    - With 'working_dir', the executable runs in the folder
      at 'working_dir'.
    - Without 'working_dir', the executable runs in the folder
      where Python was started.
    """

    # - We use shlex.split to split 'command' into arguments.
    # - 'command' is split by the normal shell rules: unquoted spaces.
    #   e.g. "echo 'say this'" becomes ["echo", "say this"]
    arguments = shlex.split(command)

    # - With cwd=working_dir, the executable runs
    #   in the folder at 'working_dir'.
    # - With cwd=None, the executable runs in the folder
    #   where Python was started.

    if stdout_file is None:
        # - With check=True, Python raises an error if the executable fails.
        subprocess.run(arguments, check=True, cwd=working_dir)

    else:
        # - With stderr=None, the error output of the executable
        #   is shown in the terminal.
        stderr = None

        if stderr_to_stdout_file:
            # - With stderr=subprocess.STDOUT, the error output
            #   of the executable goes where the standard output goes.
            stderr = subprocess.STDOUT

        # - With "w", we create the file if the file does not exist.
        # - With "w", the original contents of the file
        #   are overwritten by what we now direct to the file.
        with open(stdout_file, "w") as file:
            # - With stdout=file, we direct the standard output
            #   of the executable to the file.
            subprocess.run(
                arguments,
                check=True,
                stdout=file,
                stderr=stderr,
                cwd=working_dir,
            )
