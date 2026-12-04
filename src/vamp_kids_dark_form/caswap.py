"""Edit a child's Dark Form in the regular full CAS. Needs the running game.

CAS only offers the human form for children (no occult-form toggle). The tracker persists every
form in `occult_sim_infos`, so if the HUMAN slot holds the Dark Form data while CAS runs, the
regular editor edits it. Flow:

1. `enter_cas`: swap the HUMAN and VAMPIRE slots, mark it with `pending_occult_type = VAMPIRE`
   (the game already persists that field across the CAS trip, for its own disguise feature),
   then open CAS.
2. Entering CAS unloads the lot. On load, our `OccultTracker.post_load` wrapper sees the marker
   (child vampire, HUMAN form, pending VAMPIRE), swaps the slots back and clears the marker.
"""

from sims.occult.occult_enums import OccultType
from sims.sim_info_base_wrapper import SimInfoBaseWrapper
from sims.sim_info_types import Age

from . import appearance, log

_MARKER = OccultType.VAMPIRE


def swap_forms(sim_info):
    """Exchange the HUMAN and VAMPIRE slots and resync the live Sim. Returns False if no Dark Form."""
    tracker = sim_info.occult_tracker
    dark = appearance.dark_form_wrapper(sim_info, create=True)
    if dark is None:
        return False
    if sim_info.current_occult_types != OccultType.HUMAN:
        tracker.switch_to_occult_type(OccultType.HUMAN)
    slots = tracker._sim_info_map
    human = slots[OccultType.HUMAN]
    current_outfit = sim_info.get_current_outfit()
    human.load_outfits(sim_info.save_outfits())  # flush the live Sim into its wrapper first
    slots[OccultType.HUMAN], slots[OccultType.VAMPIRE] = dark, human
    SimInfoBaseWrapper.copy_physical_attributes(sim_info._base, dark, True)
    sim_info.load_outfits(dark.save_outfits())
    if sim_info.has_outfit(current_outfit):
        sim_info.set_current_outfit(current_outfit)
    try:  # the data swap above is complete; a failed visual refresh must not abort the caller
        sim_info.resend_physical_attributes()
        sim_info.resend_current_outfit()
        sim_info.force_resend_suntan_data()
        hair = sim_info.body_type_level_tracker
        if hair is not None:
            hair.refresh_hair_growth_commodities()
            hair.send_pending_update_request_immediate()
    except Exception:
        log.exception("dark_form_swap_refresh_failed")
    return True


def enter_cas(sim_info):
    """Swap, mark, and open CAS. Undoes the swap if CAS cannot be opened. Returns False if no Dark Form."""
    import services
    import sims4.commands

    if not swap_forms(sim_info):
        return False
    tracker = sim_info.occult_tracker
    tracker.set_pending_occult_type(_MARKER)
    try:
        client = services.client_manager().get_first_client()
        active = services.get_active_sim()
        sims4.commands.client_cheat(
            "sims.exit2cas {} {} {}".format(sim_info.id, sim_info.household_id, (active or sim_info).id), client.id
        )
    except Exception:
        tracker.set_pending_occult_type(None)
        swap_forms(sim_info)
        raise
    log.log("dark_form_cas_entered", sim=sim_info.sim_id)
    return True


def _is_marked(tracker):
    info = tracker._sim_info
    return (
        tracker._pending_occult_type == _MARKER
        and info.current_occult_types == OccultType.HUMAN
        and info.age == Age.CHILD
        and OccultType.VAMPIRE in tracker._sim_info_map
    )


_reselect_id = None


def _reselect(sim_info):
    """Remember the edited Sim; `_SetActiveSimState.on_enter` (hooked in install) then selects it."""
    global _reselect_id
    _reselect_id = sim_info.sim_id


def _install_reselect_hook():
    """Wrap the spin-up step that picks the selected Sim. Its data is a namedtuple, so replace it, not edit it."""
    from zone_spin_up_service import _SetActiveSimState

    original = _SetActiveSimState.on_enter
    if getattr(original, "_vkdf", False):
        return

    def on_enter(self, *args, **kwargs):
        global _reselect_id
        sim_id, _reselect_id = _reselect_id, None
        if sim_id:
            try:
                import services

                spin_up = services.current_zone().zone_spin_up_service
                data = spin_up._client_connect_data
                log.log("dark_form_cas_reselect", game_chose=data.active_sim_id, edited=sim_id)
                spin_up._client_connect_data = data._replace(active_sim_id=sim_id)
            except Exception:
                log.exception("dark_form_cas_reselect_failed")
        return original(self, *args, **kwargs)

    on_enter._vkdf = True
    _SetActiveSimState.on_enter = on_enter


def install():
    """Wrap OccultTracker.post_load once (swap the forms back when returning from our CAS trip), plus the reselect hook."""
    from sims.occult.occult_tracker import OccultTracker

    _install_reselect_hook()

    original = OccultTracker.post_load
    if getattr(original, "_vkdf", False):
        return

    def post_load(self):
        try:
            if _is_marked(self):
                self._pending_occult_type = None  # consume the marker; vanilla must not switch forms
                swap_forms(self._sim_info)
                log.log("dark_form_cas_restored", sim=self._sim_info.sim_id)
                _reselect(self._sim_info)
        except Exception:
            self._pending_occult_type = None
            log.exception("dark_form_cas_restore_failed")
        return original(self)

    post_load._vkdf = True
    OccultTracker.post_load = post_load
