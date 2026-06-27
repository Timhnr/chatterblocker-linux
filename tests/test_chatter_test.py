from pytest import approx

from chatterblocker_linux.chatter_test import ChatterTester, suppress_terminal_echo


def test_chatter_tester_detects_fast_duplicate_press() -> None:
    tester = ChatterTester(threshold_ms=40)

    assert tester.record_key(30, 1, 1.000) is None
    hit = tester.record_key(30, 1, 1.020)

    assert hit is not None
    assert hit.key_code == 30
    assert hit.elapsed_ms == approx(20)
    assert tester.result.counts_by_key() == {30: 1}


def test_chatter_tester_ignores_release_and_repeat_events() -> None:
    tester = ChatterTester(threshold_ms=40)

    assert tester.record_key(30, 0, 1.000) is None
    assert tester.record_key(30, 2, 1.010) is None

    assert tester.result.total_presses == 0
    assert not tester.result.has_chatter


def test_chatter_tester_allows_duplicate_at_threshold_boundary() -> None:
    tester = ChatterTester(threshold_ms=40)

    assert tester.record_key(30, 1, 1.000) is None
    assert tester.record_key(30, 1, 1.040) is None

    assert tester.result.total_presses == 2
    assert not tester.result.has_chatter


def test_suppress_terminal_echo_can_be_disabled_on_non_tty() -> None:
    with suppress_terminal_echo(enabled=False):
        assert True
