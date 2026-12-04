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


def copy_human_to_dark(sim_info):
    """Make the Dark Form identical to the human form: physical attributes, skin, genetics, all outfits.

    Returns False if the Sim has no Dark Form. A Sim in Dark Form is switched to human for the copy and
    switched back, so the live look refreshes.
    """
    from sims.sim_info_base_wrapper import SimInfoBaseWrapper

    dark = dark_form_wrapper(sim_info, create=True)
    if dark is None:
        return False
    tracker = sim_info.occult_tracker
    was_dark = sim_info.current_occult_types == OccultType.VAMPIRE
    if was_dark:
        tracker.switch_to_occult_type(OccultType.HUMAN)
    try:
        human = tracker.get_occult_sim_info(OccultType.HUMAN)
        human.load_outfits(sim_info.save_outfits())  # flush the live Sim into the human wrapper
        SimInfoBaseWrapper.copy_physical_attributes(dark, human, True)
        dark.genetic_data = human.genetic_data  # bytes; the setter replaces (copy_genetic_data would merge)
        dark.load_outfits(human.save_outfits())
    finally:
        if was_dark:
            tracker.switch_to_occult_type(OccultType.VAMPIRE)
    return True
