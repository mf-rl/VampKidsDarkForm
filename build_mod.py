"""Build dist/VampKidsDarkForm.ts4script (game bytecode needs Python 3.7) and .package (tuning)."""
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src" / "vamp_kids_dark_form"
DIST = ROOT / "dist"
SCRIPT_TARGET = DIST / "VampKidsDarkForm.ts4script"
PACKAGE_TARGET = DIST / "VampKidsDarkForm.package"
COMPILE = "import py_compile,sys;py_compile.compile(sys.argv[1],cfile=sys.argv[2],doraise=True)"

INTERACTION_TUNING_TYPE = 0xE882D22F
BUFF_TUNING_TYPE = 0x6017E896
SNIPPET_TYPE = 0x7DF2169C
SIMDATA_TYPE = 0x545AC67A
BUFF_SIMDATA_GROUP = 0x0017E8F6
DST_IMAGE_TYPE = 0x00B2D882

SHOW_ID = 0xEAA3C0DE00000001
HIDE_ID = 0xEAA3C0DE00000002
BUFF_ID = 0xEAA3C0DE00000003
INJECTOR_ID = 0xEAA3C0DE00000004


def _fnv32(value):
    result = 0x811C9DC5
    for byte in value.lower().encode("utf-8"):
        result = ((result * 0x01000193) ^ byte) & 0xFFFFFFFF
    return result


def _append_simdata_strings(data, pointers):
    for pointer_offset, value in pointers:
        struct.pack_into("<i", data, pointer_offset, len(data) - pointer_offset)
        data.extend(value.encode("utf-8") + b"\0")
    return bytes(data)


def build_hidden_buff_simdata(table_name):
    """Client SimData for an invisible buff: name/description/icon/mood all zero."""
    columns = (
        ("audio_sting_on_remove", 19, 16),
        ("mood_type", 18, 56),
        ("icon", 19, 40),
        ("buff_description", 20, 32),
        ("buff_name", 20, 36),
        ("mood_weight", 6, 64),
        ("timeout_string", 20, 68),
        ("ui_sort_order", 6, 72),
        ("audio_sting_on_add", 19, 0),
    )
    table_offset, row_offset, schema_offset, column_offset = 32, 128, 208, 232
    data = bytearray(416)
    struct.pack_into("<4sIiIiII", data, 0, b"DATA", 0x101, 24, 1, 192, 1, 0)
    struct.pack_into("<iIiIIiI", data, table_offset, 0, _fnv32(table_name), 168, 13, 80, 76, 1)
    struct.pack_into("<QII", data, row_offset, 0x8AF8B916CF64C646, 0x39B2AA4A, 0)
    struct.pack_into("<QII", data, row_offset + 16, 0x3BF33216A25546EA, 0x39B2AA4A, 0)
    struct.pack_into("<iIi", data, row_offset + 64, 0, 0, 1)  # mood_weight, timeout_string, ui_sort_order
    struct.pack_into("<iIIIiI", data, schema_offset, 0, _fnv32("Buff"), 0x71722956, 80, 8, len(columns))
    for index, (column_name, data_type, field_offset) in enumerate(columns):
        offset = column_offset + index * 20
        struct.pack_into("<iIHHIi", data, offset, 0, _fnv32(column_name), data_type, 0, field_offset, -0x80000000)
    pointers = [(table_offset, table_name), (schema_offset, "Buff")]
    pointers.extend((column_offset + i * 20, name) for i, (name, _, _) in enumerate(columns))
    return _append_simdata_strings(data, pointers)


STRING_TABLE_TYPE = 0x220557DA
STRING_TABLE_ID = 0x00D1CE0000000001  # top byte 0 = English
VANILLA_VAMPIRE_CATEGORY = 154678  # pieMenuCategory_Vampire

# (class name, instance id, string key, English pie-menu name)
CAS_ENTRY = ("EditDarkFormInCasInteraction", 0xEAA3C0DE00000010, 0xD1CE0001, "Edit Dark Form in CAS")
# Shift+Click cheat entry (any age): copy the human form over the Dark Form.
COPY_ENTRY = ("CopyHumanToDarkFormInteraction", 0xEAA3C0DE00000011, 0xD1CE0002, "Copy Human Form to Dark Form")
ENTRIES = (CAS_ENTRY, COPY_ENTRY)

CAS_INTERACTION_XML = """<?xml version="1.0" encoding="utf-8"?>
<I c="{cls}" i="interaction" m="vamp_kids_dark_form.interactions" n="VampKidsDarkForm:{cls}" s="{instance}">
  <T n="allow_autonomous">False</T>{cheat}
  <T n="category">{category}<!--pieMenuCategory_Vampire--></T>
  <V n="content_score" t="disabled" />
  <T n="display_name">0x{name_key:08X}</T>
  <E n="scoring_priority">NORMAL</E>
  <E n="target_type">ACTOR</E>
  <L n="test_globals">
    <V t="sim_info">
      <U n="sim_info">
{ages}        <V n="species" t="specified">
          <U n="specified">
            <L n="species">
              <E />
            </L>
          </U>
        </V>
        <E n="who">Actor</E>
      </U>
    </V>
    <V t="identity">
      <U n="identity">
        <T n="subjects_match">True</T>
      </U>
    </V>
  </L>
</I>
"""


CHILD_ONLY = """        <V n="ages" t="specified">
          <L n="specified">
            <E>CHILD</E>
          </L>
        </V>
"""


def cas_interaction_xml(cls, instance, name_key):
    cheat = cls == COPY_ENTRY[0]  # cheat=True: only listed when Shift is held on the Sim
    return CAS_INTERACTION_XML.format(
        cls=cls,
        instance=instance,
        name_key=name_key,
        category=VANILLA_VAMPIRE_CATEGORY,
        cheat='\n  <T n="cheat">True</T>' if cheat else "",
        ages="" if cheat else CHILD_ONLY,
    ).encode("utf-8")


def build_stbl(entries):
    """English string table: {key: text}."""
    encoded = [(key, text.encode("utf-8")) for key, text in sorted(entries.items())]
    data = bytearray(struct.pack("<4sHBQ2sI", b"STBL", 5, 0, len(encoded), b"\0\0", sum(len(t) + 1 for _, t in encoded)))
    for key, text in encoded:
        data += struct.pack("<IBH", key, 0, len(text)) + text
    return bytes(data)


def package_resources():
    def xml(*parts):
        return (ROOT / "tuning" / Path(*parts)).read_bytes()

    skin = tuple(
        (cas_interaction_xml(cls, instance, key), INTERACTION_TUNING_TYPE, 0, instance)
        for cls, instance, key, _ in ENTRIES
    )
    strings = build_stbl({key: text for _, _, key, text in ENTRIES})
    return skin + ((strings, STRING_TABLE_TYPE, 0x80000000, STRING_TABLE_ID),) + (
        (xml("interactions", "show_dark_form_child.xml"), INTERACTION_TUNING_TYPE, 0, SHOW_ID),
        (xml("interactions", "hide_dark_form_child.xml"), INTERACTION_TUNING_TYPE, 0, HIDE_ID),
        (xml("buffs", "dark_form_access.xml"), BUFF_TUNING_TYPE, 0, BUFF_ID),
        (build_hidden_buff_simdata("VampKidsDarkForm_buff_DarkFormAccess"), SIMDATA_TYPE, BUFF_SIMDATA_GROUP, BUFF_ID),
        (xml("snippets", "lot51_trait_injector.xml"), SNIPPET_TYPE, 0, INJECTOR_ID),
    )


def build_tuning_package(target=PACKAGE_TARGET):
    resources = package_resources()
    resource_offset = 96
    index = bytearray()
    payload = bytearray()
    for resource, resource_type, group, instance in resources:
        index += struct.pack(
            "<IIIIIIII",
            resource_type,
            group,
            instance >> 32,
            instance & 0xFFFFFFFF,
            resource_offset + len(payload),
            len(resource) | 0x80000000,
            len(resource),
            0x00010000,
        )
        payload += resource
    index_offset = resource_offset + len(payload)
    header = bytearray(96)
    struct.pack_into("<4sII", header, 0, b"DBPF", 2, 1)
    struct.pack_into("<III", header, 36, len(resources), index_offset, 4 + len(index))
    struct.pack_into("<IQ", header, 60, 3, index_offset)
    target.write_bytes(header + payload + struct.pack("<I", 0) + index)


def build_script():
    with tempfile.TemporaryDirectory(prefix="vkdf-") as tmp, ZipFile(str(SCRIPT_TARGET), "w", ZIP_STORED) as archive:
        for source in sorted(SOURCE.glob("*.py")):
            compiled = Path(tmp) / (source.stem + ".pyc")
            subprocess.run(["py", "-3.7", "-c", COMPILE, str(source), str(compiled)], check=True)
            archive.write(str(compiled), "vamp_kids_dark_form/{}.pyc".format(source.stem))


def main():
    if not shutil.which("py"):
        raise SystemExit("Python launcher not found. Install Python 3.7 and rerun.")
    DIST.mkdir(exist_ok=True)
    build_script()
    build_tuning_package()
    print("built", SCRIPT_TARGET, "and", PACKAGE_TARGET)


if __name__ == "__main__":
    main()
