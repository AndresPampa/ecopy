"""Reglas para rechazar una captura de PEPs o de endoflife.date antes de escribirla."""

from datetime import date, timedelta

from ecopy.models import Pep, PepBatch, PythonCycle, PythonCycleBatch
from ecopy.validate import MIN_CYCLES, MIN_PEPS, check_cycles, check_peps

TODAY = date(2026, 11, 30)


def peps(count=MIN_PEPS, **changes) -> PepBatch:
    rows = [Pep(n, f"PEP {n}", "Final", "Standards Track", "3.10") for n in range(1, count + 1)]
    for number, row in changes.items():
        rows[int(number.removeprefix("n")) - 1] = row
    return PepBatch("peps", tuple(rows))


def pep_codes(batch: PepBatch) -> list[str]:
    return [problem.code for problem in check_peps(batch)]


def test_a_normal_pep_index_has_no_problems():
    assert pep_codes(peps()) == []


def test_too_few_peps_is_rejected():
    assert pep_codes(peps(MIN_PEPS - 1)) == ["reference_too_small"]


def test_a_repeated_pep_number_is_rejected():
    assert pep_codes(peps(n2=Pep(1, "Otro", "Final", "Process", ""))) == ["reference_duplicate"]


def test_an_unknown_status_or_type_is_rejected_on_purpose():
    unknown_status = Pep(1, "x", "Superseded-ish", "Process", "")
    unknown_type = Pep(2, "x", "Final", "Rumor", "")

    assert pep_codes(peps(n1=unknown_status, n2=unknown_type)) == [
        "reference_vocabulary",
        "reference_vocabulary",
    ]


def cycle(version: str) -> PythonCycle:
    return PythonCycle(version, date(2020, 1, 1), None, None, None, None, None)


def cycles(*versions: str) -> PythonCycleBatch:
    filler = [cycle(f"1.{n}") for n in range(MIN_CYCLES)]
    return PythonCycleBatch("endoflife", (*filler, *(cycle(v) for v in versions)))


def cycle_codes(batch: PythonCycleBatch, expected: dict[str, date]) -> list[str]:
    return [problem.code for problem in check_cycles(batch, expected=expected, today=TODAY)]


def test_cycles_for_every_released_version_have_no_problems():
    assert cycle_codes(cycles("3.14", "3.15"), {"3.14": date(2025, 10, 7)}) == []


def test_too_few_cycles_is_rejected():
    batch = PythonCycleBatch("endoflife", (cycle("3.14"),))

    assert cycle_codes(batch, {}) == ["reference_too_small"]


def test_a_repeated_version_is_rejected():
    assert cycle_codes(cycles("3.14", "3.14"), {}) == ["reference_duplicate"]


def test_a_version_released_long_ago_and_missing_is_rejected():
    assert cycle_codes(cycles("3.15"), {"3.14": date(2025, 10, 7)}) == ["reference_missing"]


def test_a_recent_version_the_source_does_not_list_yet_is_not_rejected():
    recent = {"3.16": TODAY - timedelta(days=30)}

    assert cycle_codes(cycles("3.15"), recent) == []
