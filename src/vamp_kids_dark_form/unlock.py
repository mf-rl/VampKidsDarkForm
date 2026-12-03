"""Let CHILD Sims hold the vanilla Dark Form trait, without replacing any vanilla tuning.

`Trait.is_valid_trait` rejects a Sim whose age is not in `trait.ages`, and the vanilla
`trait_OccultVampire_DarkForm` leaves CHILD out. Patching the loaded tuning class is
idempotent, so it also coexists with mods (Super Rascals) that already added CHILD.
"""

from . import log

DARK_FORM_TRAIT = 149528
_registered = False


def with_age(ages, age):
    """Return `ages` (same container type) including `age`; empty/None means 'all ages' and is kept."""
    if not ages or age in ages:
        return ages
    return type(ages)(set(ages) | {age})


def _patch(manager):
    from sims.sim_info_types import Age

    trait = manager.get(DARK_FORM_TRAIT)
    if trait is None:
        log.log("dark_form_trait_missing")
        return
    before = trait.ages
    trait.ages = with_age(before, Age.CHILD)
    log.log("dark_form_trait_ages", changed=trait.ages is not before, ages=sorted(str(a) for a in trait.ages))


def register():
    """Call once while tuning loads; runs the patch when the trait manager has finished loading."""
    global _registered
    if _registered:
        return
    _registered = True
    try:
        import services
        import sims4.resources

        services.get_instance_manager(sims4.resources.Types.TRAIT).add_on_load_complete(_patch)
    except Exception:
        log.exception("dark_form_unlock_register_failed")
