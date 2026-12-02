"""Vista de /python/: el YAML manda; endoflife.date y los PEPs solo suman información."""

from datetime import UTC, date, datetime
from pathlib import Path

from ecopy.catalog import Catalog, PythonHighlight, PythonRelease
from ecopy.models import Pep, PythonCycle
from ecopy.python_info import python_view
from ecopy.store import Store

TODAY = date(2026, 11, 30)
RELEASES = (
    PythonRelease("2.5", date(2006, 9, 19), None),
    PythonRelease("3.10", date(2021, 10, 4), date(2026, 10, 1)),
    PythonRelease("3.13", date(2024, 10, 7), date(2029, 10, 31)),
    PythonRelease("3.15", date(2026, 10, 9), date(2031, 10, 31)),
)


def cycle(version, released, bugfix_until=None, eol=None, latest=None) -> PythonCycle:
    url = (
        f"https://www.python.org/downloads/release/python-{latest.replace('.', '')}/"
        if latest
        else None
    )
    return PythonCycle(version, released, bugfix_until, eol, latest, None, url)


CYCLES = {
    "3.10": cycle("3.10", date(2021, 10, 4), date(2023, 4, 5), date(2026, 10, 1), "3.10.22"),
    "3.13": cycle("3.13", date(2024, 10, 7), date(2026, 10, 1), date(2029, 10, 31), "3.13.9"),
    "3.15": cycle("3.15", date(2026, 10, 9), date(2028, 10, 9), date(2031, 10, 31), "3.15.2"),
}


def pep(number, versions, status="Final", type_="Standards Track") -> Pep:
    return Pep(number, f"PEP {number}", status, type_, versions)


PEPS = {
    634: pep(634, "3.10"),
    602: pep(602, "3.9,3.10", type_="Informational"),
    661: pep(661, "3.15", status="Accepted"),
    700: pep(700, "3.15", status="Rejected"),
    828: pep(828, "3.16", status="Accepted"),
    830: pep(830, "3.16", status="Draft"),
    831: pep(831, "3.16", status="Draft"),
}


def view(**changes):
    options = {
        "releases": RELEASES,
        "cycles": CYCLES,
        "peps": PEPS,
        "highlights": (),
        "last_ok": {"peps": datetime(2026, 11, 30, 6, tzinfo=UTC)},
        "today": TODAY,
        **changes,
    }
    return python_view(**options)


def versions(result) -> dict:
    return {v.version: v for v in result.versions}


def test_versions_come_from_the_yaml_newest_first():
    assert [v.version for v in view().versions] == ["3.15", "3.13", "3.10", "2.5"]


def test_the_phase_uses_the_yaml_end_and_the_bugfix_date_from_endoflife():
    found = versions(view())

    assert found["3.15"].phase == "bugfix"
    assert found["3.13"].phase == "security"
    assert found["3.10"].phase == "end_of_life"
    assert found["2.5"].phase == "unknown"


def test_phase_edges_are_inclusive_of_the_change_day():
    assert versions(view(today=date(2026, 10, 1)))["3.13"].phase == "security"
    assert versions(view(today=date(2026, 9, 30)))["3.13"].phase == "bugfix"
    assert versions(view(today=date(2029, 10, 31)))["3.13"].phase == "end_of_life"


def test_without_a_bugfix_date_a_supported_version_is_just_supported():
    cycles = {**CYCLES, "3.15": cycle("3.15", date(2026, 10, 9), None, date(2031, 10, 31))}

    assert versions(view(cycles=cycles))["3.15"].phase == "supported"


def test_the_yaml_end_of_support_wins_over_endoflife_which_only_warns():
    cycles = {
        **CYCLES,
        "3.13": cycle("3.13", date(2024, 10, 7), date(2026, 10, 1), date(2026, 11, 1)),
    }

    result = view(cycles=cycles)

    assert versions(result)["3.13"].phase == "security"
    assert result.warnings == (
        "3.13: fin de soporte 2029-10-31 en el YAML, 2026-11-01 en endoflife.date",
    )


def test_a_version_listed_by_endoflife_but_missing_in_the_yaml_warns():
    cycles = {**CYCLES, "3.16": cycle("3.16", date(2027, 10, 1))}

    assert view(cycles=cycles).warnings == (
        "3.16: está en endoflife.date y no en python_releases.yaml",
    )


def test_historical_gaps_of_the_yaml_do_not_warn():
    cycles = {**CYCLES, "2.5": cycle("2.5", date(2006, 9, 18), None, date(2011, 5, 26))}

    assert view(cycles=cycles).warnings == ()


def test_latest_micro_and_its_link_come_from_endoflife():
    latest = versions(view())["3.15"]

    assert (latest.latest, latest.latest_url) == (
        "3.15.2",
        "https://www.python.org/downloads/release/python-3152/",
    )


def test_each_version_lists_its_final_or_accepted_standards_track_peps():
    found = versions(view())

    assert [p.number for p in found["3.10"].peps] == [634]
    assert [p.number for p in found["3.15"].peps] == [661]
    assert found["3.15"].peps[0].url == "https://peps.python.org/pep-0661/"


def test_the_next_version_is_in_development_with_accepted_peps_and_a_draft_count():
    development = view().development

    assert development.version == "3.16"
    assert [p.number for p in development.peps] == [828]
    assert development.drafts == 2


def highlight(version="3.10", pep=634) -> PythonHighlight:
    texts = {"en": "Pattern matching", "es": "Coincidencia de patrones"}
    return PythonHighlight(version, pep, None, texts, texts)


def test_highlights_are_grouped_under_their_version():
    found = versions(view(highlights=(highlight(),)))

    assert [h.url for h in found["3.10"].highlights] == ["https://peps.python.org/pep-0634/"]
    assert found["3.10"].highlights[0].source == "PEP 634"


def test_a_highlight_citing_a_pep_of_another_version_warns():
    result = view(highlights=(highlight("3.15", 634),))

    assert result.warnings == ("destacado de 3.15: el PEP 634 es de 3.10, no de 3.15",)


def test_a_highlight_citing_an_unknown_pep_warns():
    assert view(highlights=(highlight("3.10", 9999),)).warnings == (
        "destacado de 3.10: el PEP 9999 no está en el índice",
    )


def test_without_a_pep_capture_there_are_no_lists_and_no_pep_warnings():
    result = view(peps={}, highlights=(highlight("3.15", 634),), last_ok={})

    assert all(v.peps == () for v in result.versions)
    assert result.warnings == ()
    assert result.consulted == {}


def test_consulted_dates_are_the_last_good_capture_of_each_source():
    assert view().consulted == {"peps": date(2026, 11, 30)}


ROOT = Path(__file__).resolve().parent.parent


def test_every_curated_highlight_cites_a_pep_of_its_own_version():
    """Datos reales: `catalog/python_highlights.yaml` contra la última captura de PEPs. Si falla
    después de una corrida del bot, un PEP cambió de versión: corregir el destacado."""
    catalog = Catalog.load(ROOT / "catalog")
    peps = Store(ROOT / "data").peps()
    assert peps, "falta la captura de PEPs: correr `uv run ecopy ingest --only reference`"

    result = python_view(
        releases=catalog.python_releases(),
        cycles={},
        peps=peps,
        highlights=catalog.python_highlights(),
        last_ok={},
        today=TODAY,
    )

    problems = [w for w in result.warnings if w.startswith("destacado")]
    assert problems == [], "revisar catalog/python_highlights.yaml:\n" + "\n".join(problems)
