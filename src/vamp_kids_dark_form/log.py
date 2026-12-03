"""Tiny file logger; never raises into the game."""

import json
import os
import traceback

PATH = os.path.join(
    os.path.expanduser("~"), "Documents", "Electronic Arts", "The Sims 4", "vamp_kids_dark_form.log"
)


def log(event, **fields):
    record = {"event": str(event)}
    record.update(fields)
    try:
        with open(PATH, "a") as handle:
            handle.write("[VKDF] {}\n".format(json.dumps(record, sort_keys=True, default=str)))
    except Exception:
        pass


def exception(event, **fields):
    fields["traceback"] = traceback.format_exc()
    log(event, **fields)
