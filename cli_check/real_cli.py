"""Run the installed kaggle or signate command for real, with only the network replaced.

    python real_cli.py kaggle kernels status me/demo-nb

The command's own code reads the arguments and prints the output, so a renamed option or a changed
output format shows up. Nothing is sent and no account is needed.

- kaggle: kagglesdk's one HTTP entry point returns made-up answers (see `answer`).
- signate: arguments are parsed, then the command stops before doing anything.

Accepted calls go to $CLI_CHECK_DIR/calls.txt, and what kaggle would have sent to requests.txt.
"""

import datetime
import json
import os
import socket
import sys
from pathlib import Path

STATE = Path(os.environ["CLI_CHECK_DIR"])


def no_network(*args, **kwargs):
    raise RuntimeError("cli_check: this command tried to use the network")


def note(file, item):
    with open(STATE / file, "a", encoding="utf-8") as f:
        f.write(json.dumps(item) + "\n")


def accepted(tool, argv):
    note("calls.txt", [tool, *argv])


def submission(n, score):
    from kagglesdk.competitions.types.competition_api_service import ApiSubmission
    from kagglesdk.competitions.types.submission_status import SubmissionStatus

    s = ApiSubmission()
    s.ref, s.file_name, s.date = 1000 + n, "submission.csv", datetime.datetime(2026, 1, 1, 0, n % 60)
    s.description, s.status = 'lgbm, 5 folds\n"seed 1"', SubmissionStatus.COMPLETE
    s.public_score, s.private_score = score, ""
    return s


def answer(name, request, response_type):
    note("requests.txt", [name])
    r = response_type()
    if name == "SaveKernel":
        r.ref, r.url, r.version_number = "/code/me/demo-nb", "https://www.kaggle.com/code/me/demo-nb", 1
    elif name == "GetKernelSessionStatus":
        from kagglesdk.kernels.types.kernels_enums import KernelWorkerStatus as S
        r.status = S.ERROR if "broken" in request.kernel_slug else S.COMPLETE
    elif name == "ListKernelSessionOutput":
        r.files = []
        r.log = json.dumps([{"stream_name": "stdout", "time": 1, "data": "hello from the kernel\n"},
                            {"stream_name": "stderr", "time": 2, "data": "Traceback: boom\n"}])
    elif name == "ListSubmissions":
        # A full page of 20. From the second listing on, a new one is on top and the oldest is gone.
        seen = STATE / "listed"
        page = [submission(n, "0.5") for n in range(20, 0, -1)]
        r.submissions = [submission(21, "0.77"), *page[:-1]] if seen.exists() else page
        seen.touch()
    else:
        sys.exit(f"cli_check: no made-up answer for the request {name}. "
                 "kaggle now works differently here; add the answer to cli_check/real_cli.py")
    return r


def kaggle(argv):
    from kagglesdk.kaggle_http_client import KaggleHttpClient

    KaggleHttpClient.call = lambda self, service, name, request, response_type: answer(name, request, response_type)
    from kaggle.cli import main

    try:
        main()
    except SystemExit as e:
        if e.code not in (0, None):
            raise
    accepted("kaggle", argv)


def signate(argv):
    import click
    from signate.cli import main

    # invoke() comes after the arguments are parsed
    original = click.Command.invoke
    click.Command.invoke = lambda self, ctx: (
        original(self, ctx) if isinstance(self, click.Group) else accepted("signate", argv))
    main()


if __name__ == "__main__":
    socket.socket.connect = socket.socket.connect_ex = socket.create_connection = no_network
    tool, *rest = sys.argv[1:]
    sys.argv = [tool, *rest]
    {"kaggle": kaggle, "signate": signate}[tool](rest)
