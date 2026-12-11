from app.brain import _distance_to_confidence


def test_no_hits_is_zero_confidence():
    assert _distance_to_confidence([]) == 0.0


def test_close_match_is_high_confidence():
    assert _distance_to_confidence([0.05]) > 0.9


def test_far_match_is_low_confidence():
    assert _distance_to_confidence([0.9]) < 0.2
