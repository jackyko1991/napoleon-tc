"""Run the real installer against a fake game folder."""
import shutil
import subprocess
import sys

import pytest

import config

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows installer")
LINE = 'mod "napoleon_tc.pack";'


@pytest.fixture
def box(tmp_path):
    zipdir, game, scripts = tmp_path / "zip dir", tmp_path / "game", tmp_path / "scripts"
    shutil.copytree(config.ROOT / "packaging", zipdir)
    (zipdir / "napoleon_tc.pack").write_bytes(b"pack")
    (game / "data").mkdir(parents=True)
    (game / "Napoleon.exe").write_bytes(b"")

    def run(*extra):
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", zipdir / "install.ps1",
                        "-GameDir", game, "-ScriptDir", scripts, *extra], check=True)
    return run, game / "data" / "napoleon_tc.pack", scripts / "user.script.txt"


def test_install_twice_then_remove(box):
    run, pack, script = box
    run()
    run()
    assert pack.read_bytes() == b"pack"
    assert not script.exists()
    run("-Remove")
    assert not pack.exists()


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8"])
def test_old_line_goes_and_other_mods_stay(box, encoding):
    run, _, script = box
    script.parent.mkdir()
    script.write_text(f"mod other.pack;\n{LINE}\n", encoding)
    run()
    assert script.read_text("utf-16").splitlines() == ["mod other.pack;"]


def test_unrelated_script_is_not_touched(box):
    run, _, script = box
    script.parent.mkdir()
    script.write_bytes(b"mod other.pack;\n")
    run()
    run("-Remove")
    assert script.read_bytes() == b"mod other.pack;\n"
