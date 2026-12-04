"""Read-only diagnostic cheat commands (vkdf.probe, vkdf.probe_menu). Needs the running game."""

import json
import os
import traceback

import sims4.commands
from server_commands.argument_helpers import OptionalTargetParam, get_optional_target

from . import report

LOG_PATH = os.path.join(
    os.path.expanduser("~"), "Documents", "Electronic Arts", "The Sims 4", "vamp_kids_dark_form.log"
)


def _emit(text, connection):
    sims4.commands.output(text, connection)
    try:
        with open(LOG_PATH, "a") as handle:
            handle.write(text + "\n")
    except Exception:
        pass


def _dump(label, data, connection):
    _emit("[VKDF] {}: {}".format(label, json.dumps(data, sort_keys=True, default=str)), connection)


def _vampire_sim_info(sim_id, connection):
    sim = get_optional_target(sim_id, connection)
    if sim is None:
        _emit("[VKDF] no target Sim", connection)
        return None
    return sim.sim_info


@sims4.commands.Command("vkdf.probe", command_type=sims4.commands.CommandType.Live)
def probe(sim_id: OptionalTargetParam = None, _connection=None):
    """Read-only: occult state plus appearance fingerprint of every stored form."""
    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    _dump("state", report.snapshot(sim_info), _connection)
    _dump("current form fingerprint", report.fingerprint(sim_info), _connection)
    for occult_type, wrapper in dict(sim_info.occult_tracker._sim_info_map).items():
        _dump("stored form {}".format(report.occult_name(occult_type)), report.fingerprint(wrapper), _connection)
    return True


@sims4.commands.Command("vkdf.probe_menu", command_type=sims4.commands.CommandType.Live)
def probe_menu(sim_id: OptionalTargetParam = None, _connection=None):
    """Read-only: why is (or isn't) Show/Hide Dark Form offered to this Sim?"""
    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    try:
        import services
        import sims4.resources
        from interactions.context import InteractionContext
        from interactions.priority import Priority

        sim = sim_info.get_sim_instance()
        if sim is None:
            _emit("[VKDF] Sim is not instanced (not on the active lot)", _connection)
            return False
        manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
        context = InteractionContext(sim, InteractionContext.SOURCE_PIE_MENU, Priority.High)
        offered = set(sim.super_affordances(context))
        result = {"age": sim_info.age.name, "super_affordance_count": len(offered)}
        ours = {"vkdf_show": 0xEAA3C0DE00000001, "vkdf_hide": 0xEAA3C0DE00000002, "vkdf_cas": 0xEAA3C0DE00000010}
        probes = (("show", report.SHOW_DARK_FORM), ("hide", report.HIDE_DARK_FORM)) + tuple(ours.items())
        buff = services.get_instance_manager(sims4.resources.Types.BUFF).get(0xEAA3C0DE00000003)
        result["vkdf_access_buff"] = {"found": buff is not None, "sim_has": bool(buff and sim_info.has_buff(buff))}
        result["form_available"] = sim_info.occult_tracker._occult_form_available
        for name, guid in probes:
            affordance = manager.get(guid)
            entry = {"found": affordance is not None}
            if affordance is not None:
                entry["in_super_affordances"] = affordance in offered
                try:
                    entry["test"] = str(affordance.test(sim, context))
                except Exception as exc:
                    entry["test"] = "<{}: {}>".format(type(exc).__name__, exc)
            result[name] = entry
        result["vampire_traits"] = sorted(
            "{}={}".format(getattr(t, "__name__", t), getattr(t, "guid64", "?"))
            for t in sim_info.trait_tracker.equipped_traits
            if "ampire" in getattr(t, "__name__", "") or "ccult" in getattr(t, "__name__", "")
        )
        _dump("menu probe", result, _connection)
    except Exception:
        _emit("[VKDF] menu probe failed:\n{}".format(traceback.format_exc()), _connection)
        return False
    return True
