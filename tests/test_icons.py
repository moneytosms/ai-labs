import pytest

from ailabs.scenes import ICON_DIR, ICONS, read_icon


@pytest.mark.parametrize("name", ICONS)
def test_library_icon_is_readable(name):
    assert read_icon(ICON_DIR / f"{name}.svg")


def test_no_extra_files():
    assert sorted(f.name for f in ICON_DIR.iterdir()) == sorted(f"{name}.svg" for name in ICONS)
