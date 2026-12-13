import pytest

from app.domain.jobs import JobState, can_transition


def test_pending_can_start() -> None:
    assert can_transition(JobState.PENDING, JobState.RUNNING)


def test_completed_is_terminal() -> None:
    assert not can_transition(JobState.COMPLETED, JobState.RUNNING)
    assert not can_transition(JobState.COMPLETED, JobState.CANCELLED)


def test_running_can_complete_or_fail() -> None:
    assert can_transition(JobState.RUNNING, JobState.COMPLETED)
    assert can_transition(JobState.RUNNING, JobState.FAILED)
