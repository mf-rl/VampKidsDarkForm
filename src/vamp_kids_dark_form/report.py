"""Pure, game-free helpers that describe a Sim's occult state for the probe."""

import hashlib

VAMPIRE_TRAIT = 149527
DARK_FORM_TRAIT = 149528
SHOW_DARK_FORM = 152200
HIDE_DARK_FORM = 152201


def _digest(value):
    if value is None:
        return "none"
    if isinstance(value, (bytes, bytearray)):
        data = bytes(value)
    else:
        data = repr(value).encode("utf-8")
    return "{}:{}".format(len(data), hashlib.sha1(data).hexdigest()[:10])


def _safe(getter):
    try:
        return getter()
    except Exception as exc:  # ponytail: probe must never raise into the game
        return "<{}: {}>".format(type(exc).__name__, exc)


def outfit_entries(wrapper):
    """Return {"CATEGORY:index": digest of part ids}, or an error marker."""

    def collect():
        result = {}
        for entry in wrapper.get_all_outfit_entries():
            category, index = entry[0], entry[1]
            outfit = wrapper.get_outfit(category, index)
            key = "{}:{}".format(getattr(category, "name", category), index)
            result[key] = _digest(tuple(getattr(outfit, "part_ids", ())))
        return result

    return _safe(collect)


def outfit_parts(wrapper):
    """Return {"CATEGORY:index": [part ids]} so ids can be resolved to CAS part names offline."""

    def collect():
        result = {}
        for entry in wrapper.get_all_outfit_entries():
            category, index = entry[0], entry[1]
            key = "{}:{}".format(getattr(category, "name", category), index)
            result[key] = sorted(int(p) for p in wrapper.get_outfit(category, index).part_ids)
        return result

    return _safe(collect)


def parts_diff(before, after):
    """{outfit: {"removed": [...], "added": [...]}} for outfits whose part sets differ."""
    if isinstance(before, str) or isinstance(after, str):
        return {"error": [before, after] if isinstance(before, str) else after}
    result = {}
    for key in sorted(set(before) | set(after)):
        old, new = set(before.get(key, ())), set(after.get(key, ()))
        if old != new:
            result[key] = {"removed": sorted(old - new), "added": sorted(new - old)}
    return result


def fingerprint(wrapper):
    """Cheap appearance fingerprint of a SimInfo or SimInfoBaseWrapper."""
    return {
        "age": _safe(lambda: wrapper.age.name),
        "physique": _safe(lambda: wrapper.physique),
        "skin_tone": _safe(lambda: wrapper.skin_tone),
        "skin_tone_val_shift": _safe(lambda: wrapper.skin_tone_val_shift),
        "facial_attributes": _safe(lambda: _digest(wrapper.facial_attributes)),
        "genetic_data": _safe(lambda: _digest(wrapper.genetic_data)),
        "outfits": outfit_entries(wrapper),
    }


def diff(a, b):
    """Sorted fingerprint keys that differ (outfit dicts compared whole)."""
    return sorted(key for key in a if a[key] != b.get(key))


def occult_name(key):
    """_sim_info_map keys are plain ints on the live game, enum members elsewhere."""
    return getattr(key, "name", None) or "OccultType({})".format(key)


def _has_trait(sim_info, guid):
    return any(t.guid64 == guid for t in sim_info.trait_tracker.equipped_traits)


def snapshot(sim_info):
    """Describe tracker state. `sim_info.occult_tracker` may be None."""
    tracker = getattr(sim_info, "occult_tracker", None)
    if tracker is None:
        return {"error": "no occult_tracker"}
    return {
        "sim": _safe(lambda: "{} {}".format(sim_info.first_name, sim_info.last_name)),
        "age": _safe(lambda: sim_info.age.name),
        "has_vampire_trait": _safe(lambda: _has_trait(sim_info, VAMPIRE_TRAIT)),
        "has_dark_form_trait": _safe(lambda: _has_trait(sim_info, DARK_FORM_TRAIT)),
        "occult_types": _safe(lambda: sorted(occult_name(t) for t in sim_info.occult_types)),
        "current_occult_types": _safe(lambda: sorted(occult_name(t) for t in tracker.get_current_occult_types())),
        "form_available": _safe(lambda: tracker.is_occult_form_available),
        "stored_forms": _safe(lambda: sorted(occult_name(t) for t in tracker._sim_info_map)),
    }
