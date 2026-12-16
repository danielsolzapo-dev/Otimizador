"""Separate Windows integration test. Never touch real registry preferences."""
import time
from unittest.mock import patch
from optimizer import desktop, core
from test_optimizer import OptimizerTests


def check(window):
    def wait(condition):
        for _ in range(250):
            if window.evaluate_js(condition):
                return
            time.sleep(.08)
        raise AssertionError(condition)

    try:
        window.events.loaded.wait(20)
        wait("document.querySelectorAll('.metric').length===4 && !pending")
        isolated = OptimizerTests("test_click_roundtrip")
        try:
            isolated.setUp()
            assert not core.STATE_PATH.exists()
            window.evaluate_js("document.getElementById('oneClick').click()")
            wait("!!document.getElementById('quickUndo') && !writing")
            assert len(core.saved_changes()) == 12
            window.evaluate_js("window.confirm=()=>true;document.getElementById('quickUndo').click()")
            wait("!!document.getElementById('reviewAgain') && !writing")
            assert not isolated.values and not core.saved_changes()
            window.evaluate_js("extra('maximum')")
            wait("!!document.getElementById('applyMax')")
            window.evaluate_js("document.getElementById('applyMax').click()")
            wait("!!document.getElementById('saveMax') && !writing")
            assert len(core.saved_changes()) >= 22
            window.evaluate_js("document.getElementById('returnMax').click()")
            wait("!!document.getElementById('undoMax')")
            window.evaluate_js("document.getElementById('undoMax').click()")
            wait("!!document.getElementById('returnMax') && !writing")
            assert not isolated.values and not core.saved_changes()
            success.append(True)
        finally:
            isolated.doCleanups()
    finally:
        window.destroy()


if __name__ == "__main__":
    success = []
    desktop.run(check)
    raise SystemExit(0 if success else 1)
