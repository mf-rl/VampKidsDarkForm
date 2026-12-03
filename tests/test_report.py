from types import SimpleNamespace

from vamp_kids_dark_form import report


class Name:
    def __init__(self, name):
        self.name = name


class Wrapper:
    def __init__(self, physique, parts):
        self.age = Name("CHILD")
        self.physique = physique
        self.skin_tone = 1
        self.skin_tone_val_shift = 0.0
        self.facial_attributes = b"abc"
        self.genetic_data = b"xyz"
        self._parts = parts

    def get_all_outfit_entries(self):
        return [(Name("EVERYDAY"), 0)]

    def get_outfit(self, category, index):
        return SimpleNamespace(part_ids=self._parts)


def test_identical_forms_do_not_differ():
    a = report.fingerprint(Wrapper("p", (1, 2)))
    b = report.fingerprint(Wrapper("p", (1, 2)))
    assert report.diff(a, b) == []


def test_changed_outfit_and_physique_are_reported():
    base = report.fingerprint(Wrapper("p", (1, 2)))
    alt = report.fingerprint(Wrapper("q", (1, 3)))
    assert report.diff(base, alt) == ["outfits", "physique"]


def test_broken_wrapper_never_raises():
    assert report.fingerprint(object())["physique"].startswith("<AttributeError")


def test_snapshot_without_tracker():
    assert report.snapshot(SimpleNamespace(occult_tracker=None)) == {"error": "no occult_tracker"}
