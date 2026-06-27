from chatterblocker_linux.filter import ChatterFilter

KeyEvent = tuple[int, int, float]


def forwarded_events(filter_: ChatterFilter, events: list[KeyEvent]) -> list[KeyEvent]:
    return [
        event
        for event in events
        if filter_.should_forward_key(
            key_code=event[0],
            key_value=event[1],
            timestamp=event[2],
        )
    ]


def test_blocks_second_press_inside_threshold_and_matching_release() -> None:
    filter_ = ChatterFilter(threshold_ms=40)

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 0, 1.010) is True
    assert filter_.should_forward_key(30, 1, 1.020) is False
    assert filter_.should_forward_key(30, 0, 1.025) is False


def test_allows_press_after_threshold() -> None:
    filter_ = ChatterFilter(threshold_ms=40)

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 0, 1.010) is True
    assert filter_.should_forward_key(30, 1, 1.050) is True
    assert filter_.should_forward_key(30, 0, 1.060) is True


def test_repeats_are_forwarded() -> None:
    filter_ = ChatterFilter(threshold_ms=40)

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 2, 1.010) is True


def test_zero_key_threshold_disables_filtering_for_that_key() -> None:
    filter_ = ChatterFilter(threshold_ms=40, key_thresholds_ms={30: 0})

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 1, 1.001) is True


def test_key_threshold_can_be_higher_than_global_threshold() -> None:
    filter_ = ChatterFilter(threshold_ms=40, key_thresholds_ms={30: 80})

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 0, 1.010) is True
    assert filter_.should_forward_key(30, 1, 1.050) is False
    assert filter_.should_forward_key(30, 0, 1.055) is False


def test_key_without_override_uses_global_threshold() -> None:
    filter_ = ChatterFilter(threshold_ms=40, key_thresholds_ms={30: 80})

    assert filter_.should_forward_key(31, 1, 1.000) is True
    assert filter_.should_forward_key(31, 0, 1.010) is True
    assert filter_.should_forward_key(31, 1, 1.050) is True
    assert filter_.should_forward_key(31, 0, 1.055) is True


def test_simulated_chatter_event_stream_drops_duplicate_press_and_release() -> None:
    filter_ = ChatterFilter(threshold_ms=40)
    events = [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (30, 1, 1.018),
        (30, 0, 1.022),
    ]

    assert forwarded_events(filter_, events) == [
        (30, 1, 1.000),
        (30, 0, 1.010),
    ]


def test_simulated_chatter_event_stream_keeps_other_keys() -> None:
    filter_ = ChatterFilter(threshold_ms=40)
    events = [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (31, 1, 1.018),
        (31, 0, 1.022),
        (30, 1, 1.025),
        (30, 0, 1.030),
    ]

    assert forwarded_events(filter_, events) == [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (31, 1, 1.018),
        (31, 0, 1.022),
    ]


def test_simulated_chatter_event_stream_allows_real_later_repeat() -> None:
    filter_ = ChatterFilter(threshold_ms=40)
    events = [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (30, 1, 1.018),
        (30, 0, 1.022),
        (30, 1, 1.090),
        (30, 0, 1.100),
    ]

    assert forwarded_events(filter_, events) == [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (30, 1, 1.090),
        (30, 0, 1.100),
    ]


def test_simulated_chatter_event_stream_respects_zero_key_override() -> None:
    filter_ = ChatterFilter(threshold_ms=40, key_thresholds_ms={30: 0})
    events = [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (30, 1, 1.018),
        (30, 0, 1.022),
    ]

    assert forwarded_events(filter_, events) == events


def test_press_exactly_at_threshold_is_allowed() -> None:
    filter_ = ChatterFilter(threshold_ms=40)

    assert filter_.should_forward_key(30, 1, 1.000) is True
    assert filter_.should_forward_key(30, 0, 1.010) is True
    assert filter_.should_forward_key(30, 1, 1.040) is True
    assert filter_.should_forward_key(30, 0, 1.050) is True


def test_multiple_chatter_impulses_are_suppressed_until_each_release() -> None:
    filter_ = ChatterFilter(threshold_ms=40)
    events = [
        (30, 1, 1.000),
        (30, 0, 1.010),
        (30, 1, 1.015),
        (30, 0, 1.016),
        (30, 1, 1.020),
        (30, 0, 1.021),
    ]

    assert forwarded_events(filter_, events) == [
        (30, 1, 1.000),
        (30, 0, 1.010),
    ]


def test_release_without_prior_press_is_forwarded() -> None:
    filter_ = ChatterFilter(threshold_ms=40)

    assert filter_.should_forward_key(30, 0, 1.000) is True


def test_auto_repeat_is_forwarded_even_inside_threshold() -> None:
    filter_ = ChatterFilter(threshold_ms=40)
    events = [
        (30, 1, 1.000),
        (30, 2, 1.010),
        (30, 2, 1.020),
        (30, 0, 1.030),
    ]

    assert forwarded_events(filter_, events) == events
