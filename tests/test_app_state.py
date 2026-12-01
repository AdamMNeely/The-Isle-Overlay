import copy
from datetime import datetime, timezone

from core.app_state import AppState
from core.models import Position
from core.settings import DEFAULT_SETTINGS


def _position(x):
    return Position(x, 0, 0, datetime.now(timezone.utc))


def test_fix_age_resets_on_every_read_including_unchanged_ones():
    state = AppState(copy.deepcopy(DEFAULT_SETTINGS))
    confirmed = []
    state.position_confirmed.connect(lambda: confirmed.append(True))
    assert state.fix_age() is None
    state.confirm_position()
    assert state.fix_age() is None and not confirmed

    state.update_position(_position(1))
    first = state.last_fix_at
    assert state.fix_age(first + 45) == 45

    state.last_fix_at = first - 100
    state.update_position(_position(1))
    assert state.last_fix_at >= first and confirmed

    state.last_fix_at = first - 100
    state.confirm_position()
    assert state.last_fix_at >= first
