import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import build_mod
from vamp_kids_dark_form import unlock

sys.path.insert(0, str(Path(build_mod.ROOT / "tools")))
from dbpf import Package  # noqa: E402


def test_with_age_adds_child_once_and_keeps_container_type():
    assert unlock.with_age(frozenset({3, 4}), 2) == frozenset({2, 3, 4})
    assert isinstance(unlock.with_age((3, 4), 2), tuple)
    assert unlock.with_age(frozenset({2, 3}), 2) == frozenset({2, 3})


def test_with_age_keeps_empty_meaning_all_ages():
    assert not unlock.with_age(frozenset(), 2)
    assert unlock.with_age(None, 2) is None


def test_tuning_xml_is_well_formed_and_ids_are_consistent():
    show = ET.parse(build_mod.ROOT / "tuning/interactions/show_dark_form_child.xml").getroot()
    hide = ET.parse(build_mod.ROOT / "tuning/interactions/hide_dark_form_child.xml").getroot()
    buff = ET.parse(build_mod.ROOT / "tuning/buffs/dark_form_access.xml").getroot()
    injector = ET.parse(build_mod.ROOT / "tuning/snippets/lot51_trait_injector.xml").getroot()
    assert int(show.get("s")) == build_mod.SHOW_ID
    assert int(hide.get("s")) == build_mod.HIDE_ID
    assert int(buff.get("s")) == build_mod.BUFF_ID
    assert int(injector.get("s")) == build_mod.INJECTOR_ID
    granted = [int(t.text) for t in buff.find("L[@n='super_affordances']")]
    assert granted == [build_mod.SHOW_ID, build_mod.HIDE_ID, build_mod.CAS_ENTRY[1]]
    assert int(injector.find(".//T[@n='buff_type']").text) == build_mod.BUFF_ID
    assert show.get("m") == hide.get("m") == "vamp_kids_dark_form.interactions"


def test_cas_interaction_is_valid_xml_naming_a_real_class():
    cls, instance, key, text = build_mod.CAS_ENTRY
    root = ET.fromstring(build_mod.cas_interaction_xml(cls, instance, key))
    assert root.get("c") == cls and int(root.get("s")) == instance
    assert "class {}(".format(cls) in (build_mod.SOURCE / "interactions.py").read_text()
    assert text.encode() in build_mod.build_stbl({key: text})


def test_package_round_trips_through_dbpf_reader(tmp_path):
    target = tmp_path / "t.package"
    build_mod.build_tuning_package(target)
    package = Package(str(target))
    keys = {(e[0], e[1], e[2]) for e in package.entries}
    assert keys == {
        (build_mod.INTERACTION_TUNING_TYPE, 0, build_mod.CAS_ENTRY[1]),
        (build_mod.STRING_TABLE_TYPE, 0x80000000, build_mod.STRING_TABLE_ID),
        (build_mod.INTERACTION_TUNING_TYPE, 0, build_mod.SHOW_ID),
        (build_mod.INTERACTION_TUNING_TYPE, 0, build_mod.HIDE_ID),
        (build_mod.BUFF_TUNING_TYPE, 0, build_mod.BUFF_ID),
        (build_mod.SIMDATA_TYPE, build_mod.BUFF_SIMDATA_GROUP, build_mod.BUFF_ID),
        (build_mod.SNIPPET_TYPE, 0, build_mod.INJECTOR_ID),
    }
    show = next(e for e in package.entries if e[2] == build_mod.SHOW_ID)
    assert package.read(show).startswith(b"<?xml")
