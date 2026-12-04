"""Edit the stored Dark Form of a Sim directly. Needs the running game.

The tracker keeps one SimInfoBaseWrapper per form and, on a form switch, copies the target
wrapper's physical attributes onto the live Sim (`copy_physical_attributes(live, wrapper)`).
So the wrapper is the source of truth: edit it, and mirror to the live Sim only when the Sim
is currently in Dark Form.
"""

from sims.occult.occult_enums import OccultType


def dark_form_wrapper(sim_info, create=False):
    """The stored VAMPIRE wrapper; with `create`, build it first (as the engine does on a first switch)."""
    tracker = sim_info.occult_tracker
    wrapper = tracker.get_occult_sim_info(OccultType.VAMPIRE)
    if wrapper is None and create and tracker.has_occult_type(OccultType.VAMPIRE):
        tracker._generate_sim_info(OccultType.VAMPIRE, False)
        wrapper = tracker.get_occult_sim_info(OccultType.VAMPIRE)
    return wrapper
