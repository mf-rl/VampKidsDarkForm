"""Cheat commands for probing child vampire Dark Form. Needs the running game."""

import json
import os
import traceback

import sims4.commands
from server_commands.argument_helpers import OptionalTargetParam, get_optional_target
from sims.occult.occult_enums import OccultType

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


@sims4.commands.Command("vkdf.probe_generate", command_type=sims4.commands.CommandType.Live)
def probe_generate(sim_id: OptionalTargetParam = None, _connection=None):
    """Mutating: create the VAMPIRE alt form if missing, then diff it against the current form."""
    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    tracker = sim_info.occult_tracker
    if not tracker.has_occult_type(OccultType.VAMPIRE):
        _emit("[VKDF] Sim is not a vampire (occult_types lacks VAMPIRE); aborting", _connection)
        return False
    try:
        if tracker.get_occult_sim_info(OccultType.VAMPIRE) is None:
            tracker._generate_sim_info(OccultType.VAMPIRE, False)
        alt = tracker.get_occult_sim_info(OccultType.VAMPIRE)
        _emit("[VKDF] alt form present: {}".format(alt is not None), _connection)
        if alt is not None:
            base = report.fingerprint(sim_info)
            other = report.fingerprint(alt)
            _dump("alt form fingerprint", other, _connection)
            _emit("[VKDF] keys differing current vs alt: {}".format(report.diff(base, other)), _connection)
    except Exception as exc:
        _emit("[VKDF] _generate_sim_info failed: {!r}\n{}".format(exc, traceback.format_exc()), _connection)
        return False
    _dump("state after", report.snapshot(sim_info), _connection)
    return True


@sims4.commands.Command("vkdf.probe_switch", command_type=sims4.commands.CommandType.Live)
def probe_switch(sim_id: OptionalTargetParam = None, _connection=None):
    """Mutating: force form available, enter VAMPIRE form, fingerprint, then return to HUMAN."""
    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    tracker = sim_info.occult_tracker
    if not tracker.has_occult_type(OccultType.VAMPIRE):
        _emit("[VKDF] Sim is not a vampire; aborting", _connection)
        return False
    before = report.fingerprint(sim_info)
    parts_before = report.outfit_parts(sim_info)
    ok = True
    try:
        tracker._occult_form_available = True
        tracker.switch_to_occult_type(OccultType.VAMPIRE)
        _dump("state in dark form", report.snapshot(sim_info), _connection)
        inside = report.fingerprint(sim_info)
        _dump("dark form fingerprint", inside, _connection)
        _emit("[VKDF] keys differing human vs dark: {}".format(report.diff(before, inside)), _connection)
        _dump("dark form part ids", report.outfit_parts(sim_info), _connection)
    except Exception as exc:
        ok = False
        _emit("[VKDF] switch failed: {!r}\n{}".format(exc, traceback.format_exc()), _connection)
    finally:
        try:
            tracker.switch_to_occult_type(OccultType.HUMAN)
        except Exception:
            _emit("[VKDF] switch back failed:\n{}".format(traceback.format_exc()), _connection)
    _dump("state after return", report.snapshot(sim_info), _connection)
    _emit(
        "[VKDF] keys differing human BEFORE vs AFTER round trip: {}".format(
            report.diff(before, report.fingerprint(sim_info))
        ),
        _connection,
    )
    _dump("human part ids before", parts_before, _connection)
    _dump(
        "human part ids removed/added by round trip",
        report.parts_diff(parts_before, report.outfit_parts(sim_info)),
        _connection,
    )
    return ok


def _hold_form(sim_id, connection, occult_type):
    sim_info = _vampire_sim_info(sim_id, connection)
    if sim_info is None:
        return False
    tracker = sim_info.occult_tracker
    if not tracker.has_occult_type(OccultType.VAMPIRE):
        _emit("[VKDF] Sim is not a vampire; aborting", connection)
        return False
    try:
        tracker._occult_form_available = True
        tracker.switch_to_occult_type(occult_type)
    except Exception:
        _emit("[VKDF] switch failed:\n{}".format(traceback.format_exc()), connection)
        return False
    _dump("state", report.snapshot(sim_info), connection)
    return True


@sims4.commands.Command("vkdf.dark_on", command_type=sims4.commands.CommandType.Live)
def dark_on(sim_id: OptionalTargetParam = None, _connection=None):
    """Mutating: enter VAMPIRE form and STAY there so the result can be inspected visually."""
    return _hold_form(sim_id, _connection, OccultType.VAMPIRE)


@sims4.commands.Command("vkdf.dark_off", command_type=sims4.commands.CommandType.Live)
def dark_off(sim_id: OptionalTargetParam = None, _connection=None):
    """Mutating: return to HUMAN form."""
    return _hold_form(sim_id, _connection, OccultType.HUMAN)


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


@sims4.commands.Command("vkdf.swap", command_type=sims4.commands.CommandType.Live)
def swap(sim_id: OptionalTargetParam = None, _connection=None):
    """EXPERIMENT, mutating: swap the stored HUMAN and VAMPIRE forms (run again to undo)."""
    from . import caswap

    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    try:
        before = {str(k): report.fingerprint(w)["skin_tone"] for k, w in sim_info.occult_tracker._sim_info_map.items()}
        if not caswap.swap_forms(sim_info):
            _emit("[VKDF] Sim has no Dark Form", _connection)
            return False
        after = {str(k): report.fingerprint(w)["skin_tone"] for k, w in sim_info.occult_tracker._sim_info_map.items()}
        _dump("skin tone per slot before", before, _connection)
        _dump("skin tone per slot after", after, _connection)
        _dump("live", report.fingerprint(sim_info), _connection)
    except Exception:
        _emit("[VKDF] swap failed:\n{}".format(traceback.format_exc()), _connection)
        return False
    return True


def _contains(value, target, depth=0):
    if value is target:
        return True
    if depth > 3:
        return False
    if isinstance(value, dict):
        return any(_contains(k, target, depth + 1) or _contains(v, target, depth + 1) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(_contains(v, target, depth + 1) for v in value)
    return False


@sims4.commands.Command("vkdf.probe_provider", command_type=sims4.commands.CommandType.Live)
def probe_provider(sim_id: OptionalTargetParam = None, _connection=None):
    """Read-only: which traits/buffs reference Show Dark Form, and does this Sim have them?"""
    sim_info = _vampire_sim_info(sim_id, _connection)
    if sim_info is None:
        return False
    try:
        import services
        import sims4.resources

        target = services.get_instance_manager(sims4.resources.Types.INTERACTION).get(report.SHOW_DARK_FORM)
        equipped = set(sim_info.trait_tracker.equipped_traits)
        found = {}
        for kind, resource in (("trait", sims4.resources.Types.TRAIT), ("buff", sims4.resources.Types.BUFF)):
            for tuned in services.get_instance_manager(resource).types.values():
                for attr in dir(tuned):
                    if attr.startswith("__"):
                        continue
                    try:
                        hit = _contains(getattr(tuned, attr), target)
                    except Exception:
                        continue
                    if hit:
                        name = "{}:{}={}".format(kind, getattr(tuned, "__name__", tuned), getattr(tuned, "guid64", "?"))
                        found.setdefault(name, {"attrs": [], "sim_has": None})["attrs"].append(attr)
                        if kind == "trait":
                            found[name]["sim_has"] = tuned in equipped
                        else:
                            try:
                                found[name]["sim_has"] = bool(sim_info.has_buff(tuned))
                            except Exception:
                                pass
        _dump("providers of Show Dark Form", {"age": sim_info.age.name, "providers": found}, _connection)
    except Exception:
        _emit("[VKDF] provider probe failed:\n{}".format(traceback.format_exc()), _connection)
        return False
    return True
