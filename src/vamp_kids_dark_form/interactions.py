"""Show/Hide Dark Form pie-menu interactions for child vampires. Needs the running game."""

from interactions.base.immediate_interaction import ImmediateSuperInteraction
from interactions.base.super_interaction import SuperInteraction
from sims.occult.occult_enums import OccultType
from sims4.localization import LocalizationHelperTuning
from ui.ui_dialog_notification import UiDialogNotification

from . import appearance, caswap, log, unlock

# Vanilla loots that mark a deliberate manual form (keeps vanilla autonomy from undoing it).
LOOT_ADD_MANUAL_DARK_FORM = 152266
LOOT_REMOVE_MANUAL_DARK_FORM = 152267


class _DarkFormChildInteraction(SuperInteraction):
    target_form = OccultType.HUMAN
    manual_loot = None
    name = "unknown"

    @classmethod
    def _tuning_loaded_callback(cls):
        unlock.register()
        caswap.install()
        return super()._tuning_loaded_callback()

    def _apply_manual_loot(self):
        import services
        import sims4.resources

        loot = services.get_instance_manager(sims4.resources.Types.ACTION).get(self.manual_loot)
        if loot is None:
            log.log("manual_loot_missing", loot=self.manual_loot)
            return
        loot.apply_to_resolver(self.get_resolver())

    def _run_interaction_gen(self, timeline):
        try:
            yield from super()._run_interaction_gen(timeline)
        except Exception:  # a missing child clip must not stop the form change
            log.exception("dark_form_animation_failed", interaction=self.name)
        sim_info = self.sim.sim_info
        try:
            tracker = sim_info.occult_tracker
            tracker._occult_form_available = True
            tracker.switch_to_occult_type(self.target_form)
            appearance.refresh_live(sim_info)
            self._apply_manual_loot()
            log.log("dark_form_switched", interaction=self.name, sim=sim_info.sim_id, form=str(self.target_form))
        except Exception:
            log.exception("dark_form_switch_failed", interaction=self.name)
            return False
        return True


class EditDarkFormInCasInteraction(ImmediateSuperInteraction):
    """Open the regular full CAS on the Dark Form (see caswap)."""

    def _notify(self, text):
        dialog = UiDialogNotification.TunableFactory().default(owner=self.sim, resolver=self.get_resolver())
        dialog.title = lambda *args, **kwargs: LocalizationHelperTuning.get_raw_text("Dark Form")
        dialog.text = lambda *args, **kwargs: LocalizationHelperTuning.get_raw_text(text)
        dialog.show_dialog()

    def _run_interaction_gen(self, timeline):
        yield from super()._run_interaction_gen(timeline)
        try:
            if caswap.enter_cas(self.sim.sim_info):
                return True
            self._notify("This Sim has no Dark Form.")
        except Exception:
            log.exception("dark_form_cas_failed")
            self._notify("Could not open CAS for the Dark Form. See vamp_kids_dark_form.log.")
        return False


class CopyHumanToDarkFormInteraction(EditDarkFormInCasInteraction):
    """Shift+Click cheat: make the Dark Form look exactly like the human form."""

    def _run_interaction_gen(self, timeline):
        yield from ImmediateSuperInteraction._run_interaction_gen(self, timeline)
        try:
            if appearance.copy_human_to_dark(self.sim.sim_info):
                self._notify("The Dark Form now matches the human form.")
                log.log("dark_form_copied_from_human", sim=self.sim.sim_info.sim_id)
                return True
            self._notify("This Sim has no Dark Form.")
        except Exception:
            log.exception("dark_form_copy_failed")
            self._notify("Could not copy the form. See vamp_kids_dark_form.log.")
        return False


class ShowDarkFormChildInteraction(_DarkFormChildInteraction):
    target_form = OccultType.VAMPIRE
    manual_loot = LOOT_ADD_MANUAL_DARK_FORM
    name = "show"


class HideDarkFormChildInteraction(_DarkFormChildInteraction):
    target_form = OccultType.HUMAN
    manual_loot = LOOT_REMOVE_MANUAL_DARK_FORM
    name = "hide"
