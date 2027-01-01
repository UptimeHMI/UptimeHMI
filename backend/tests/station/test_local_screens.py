"""Who gets in at a client PC's own screens, and how that PC starts while its server is off."""

import ssl
from types import SimpleNamespace

import pytest

from station.client import pairing
from station.client.local.people import People
from station.client.server_off import keep_authority, kept_authority
from station.client.session import screens_address
from station.sequences.visits import Visits
from station.server.config import Account
from station.server.passwords import NO_PASSWORD, check_value, is_check_value, matches


def test_a_check_value_recognises_a_password_without_holding_it():
    check = check_value("correct horse")
    assert "correct horse" not in check and check != check_value("correct horse")
    assert matches(check, "correct horse") and not matches(check, "correct hors")
    for broken in ("", ".", "a.b", "AAAA.AAAA", check.partition(".")[0]):
        assert not matches(broken, "") and not is_check_value(broken)
    assert is_check_value(check) and not is_check_value(None)
    assert is_check_value(NO_PASSWORD) and not matches(NO_PASSWORD, "")


def test_a_visit_ticket_works_once_and_only_where_it_was_meant(tmp_path):
    visits = Visits(tmp_path / "people.json")
    ana = {"name": "ana", "role": "operator"}
    assert visits.redeem(visits.ticket(ana, "line", "pc-1"), "line", "pc-2") is None
    assert visits.redeem(visits.ticket(ana, "line", "pc-1"), "other", "pc-1") is None
    assert visits.redeem(None, "line", "pc-1") is None and visits.known("pc-1") == []
    ticket = visits.ticket(ana, "line", "pc-1")
    assert visits.redeem(ticket, "line", "pc-1") == ana
    assert visits.redeem(ticket, "line", "pc-1") is None
    assert Visits(tmp_path / "people.json").known("pc-1") == ["ana"]
    # Whoever sits at the server itself has no password to sign in with anywhere else.
    local = {"name": "Local engineer", "role": "engineer", "local": True}
    assert visits.redeem(visits.ticket(local, "line", "pc-1"), "line", "pc-1")
    assert visits.known("pc-1") == ["ana"]


def _person(name, role, password):
    return {"name": name, "role": role, "check": check_value(password)}


def _cookie(header):
    return header.split(";")[0].partition("=")[2]


def test_known_people_get_in_and_nobody_can_set_up_a_project_here():
    people = People()
    assert people.user("") is None
    ana, eng = _person("ana", "operator", "a-secret"), _person("eng", "engineer", "e-secret")
    people.follow({"line": [ana, eng], "bay": [ana]})
    assert matches(people.accounts["ana"].check, "a-secret")
    assert not matches(people.accounts["ana"].check, "e-secret")
    assert people.accounts["ana"].projects == ["line", "bay"]
    assert people.accounts["eng"] == Account(eng["check"], "operator", ["line"])

    key = people.key({"name": "eng", "role": "admin"}, "line")
    assert people.go_on("guess") is None and people.go_on(None) is None
    token = _cookie(people.go_on(key))
    user = people.user(token)
    assert (user["role"], user["projects"], user["thisPc"]) == ("operator", ["line"], True)
    # Removed on the server: the next copy ends the session here too.
    people.follow({"line": [ana]})
    assert people.user(token) is None


def test_without_accounts_everyone_at_this_pc_is_an_operator():
    people = People()
    people.follow({"line": None})
    user = people.user("")
    assert (user["role"], user["projects"]) == ("operator", ["line"])
    people.follow({"line": [_person("ana", "viewer", "x")]})
    assert people.user("") is None


def test_only_a_silent_server_counts_as_off(tmp_path):
    authority = b"certificate"
    keep_authority(tmp_path, "10.0.0.5", 4188, authority)
    settings = {"pinned": {"10.0.0.5:4188": pairing.fingerprint(authority)}}

    def kept(error, settings=settings, port=4188):
        return kept_authority(tmp_path, settings, "10.0.0.5", port, error)

    assert kept(TimeoutError()) == kept(ConnectionRefusedError()) == authority
    # It answered, but could not prove that it is the server this PC trusts.
    assert kept(ssl.SSLCertVerificationError()) is None and kept(ValueError()) is None
    assert kept(TimeoutError(), port=4190) is None
    assert kept(TimeoutError(), {"pinned": {"10.0.0.5:4188": "another"}}) is None
    assert kept(TimeoutError(), {}) is None


@pytest.mark.parametrize(
    ("project", "off", "own", "address"),
    [
        ("", False, None, "https://s/projects#logger=1.t"),
        ("line 1", False, None, "https://s/projects/line%201/#screens&logger=1.t"),
        ("line", True, "http://pc/projects/line/#screens", None),
        ("line", True, None, "https://s/projects/line/#screens&logger=1.t"),
    ],
)
def test_the_panel_opens_where_somebody_answers(project, off, own, address):
    sequences = SimpleNamespace(own_screens=lambda _: own)
    logger = SimpleNamespace(port=1, token="t", sequences=sequences)
    expected = address or f"{own}&logger=1.t"
    assert screens_address("https://s", project, logger, off) == expected
