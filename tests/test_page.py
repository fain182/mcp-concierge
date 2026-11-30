import datetime
import os
import re
import subprocess
import sys
import tomllib
from html import escape
from importlib.resources import files

import pytest

from mcp_concierge import SetupPage

CLIENTS = [
    (f.name, tomllib.loads(f.read_text(encoding="utf-8")))
    for f in files("mcp_concierge").joinpath("clients").iterdir()
    if f.name.endswith(".toml")
]


def test_imports_under_a_locale_that_is_not_utf8():
    env = {**os.environ, "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}
    subprocess.run([sys.executable, "-c", "import mcp_concierge"], env=env, check=True)


def test_shows_every_client():
    html = SetupPage("Weather").render().decode()
    for _, client in CLIENTS:
        assert f">{client['name']}</button>" in html


def test_no_client_starts_selected():
    html = SetupPage("Weather").render().decode()
    assert '" aria-pressed="true">' not in html
    for i in range(len(CLIENTS)):
        assert f'<section id="client-{i}" hidden>' in html


def test_how_to_try_it_starts_hidden():
    assert '<div class="card" id="try" hidden>' in SetupPage("Weather").render().decode()


def test_steps_start_hidden():
    assert '<div class="card" id="steps" hidden>' in SetupPage("Weather").render().decode()


def test_escapes_the_server_name():
    html = SetupPage("<script>x</script>").render().decode()
    assert "<script>x</script>" not in html
    assert "&lt;script&gt;x&lt;/script&gt;" in html


def test_escapes_the_server_name_for_the_install_link():
    assert 'data-name="a&quot;b"' in SetupPage('a"b').render().decode()


def test_clients_with_an_install_url_get_an_install_button():
    html = SetupPage("Weather").render().decode()
    for _, client in CLIENTS:
        if "install_url" in client:
            assert f'class="install" data-template="{escape(client["install_url"])}"' in html


def test_without_oauth_says_no_authentication():
    html = SetupPage("Weather").render().decode()
    assert "No authentication" in html
    assert "sign in to <b>Weather</b>" not in html


def test_with_oauth_asks_to_sign_in_to_the_server():
    html = SetupPage("Weather", oauth=True).render().decode()
    assert "No authentication" not in html
    assert "sign in to <b>Weather</b>" in html


def test_shows_the_examples_escaped():
    html = SetupPage("Weather", examples=["Rain < 5mm?"]).render().decode()
    assert "<li>Rain &lt; 5mm?</li>" in html


def test_rejects_a_single_string_as_examples():
    with pytest.raises(TypeError):
        SetupPage("Weather", examples="Will it rain?")


def test_without_examples_suggests_asking_anything():
    html = SetupPage("Weather").render().decode()
    assert 'class="examples"' not in html
    assert "ask something Weather can help with" in html


def test_clients_that_need_the_address_get_a_copy_box():
    html = SetupPage("Weather").render().decode()
    clients_with_copy = sum(any("{copy}" in s for s in c["steps"]) for _, c in CLIENTS)
    assert html.count('class="url"') == clients_with_copy + 1  # Other


def test_other_is_the_last_choice():
    html = SetupPage("Weather").render().decode()
    assert f'data-client="client-{len(CLIENTS)}" aria-pressed="false">Other</button>' in html


def test_is_not_indexed():
    assert '<meta name="robots" content="noindex' in SetupPage("Weather").render().decode()


def test_does_not_send_its_address_to_the_sites_it_links():
    assert '<meta name="referrer" content="no-referrer">' in SetupPage("Weather").render().decode()


def test_embeds_screenshots_in_the_page():
    html = SetupPage("Weather").render().decode()
    assert '<img class="screenshot" src="data:image/webp;base64,' in html


@pytest.mark.parametrize(("file", "client"), CLIENTS, ids=[f for f, _ in CLIENTS])
class TestClientData:
    def test_has_steps_and_a_note(self, file, client):
        assert client["steps"], f"{file}: no steps"
        assert client["note"], f"{file}: no note"

    def test_an_install_url_has_a_label_and_a_step_that_shows_it(self, file, client):
        if "install_url" in client:
            assert client["install_label"], f"{file}: no install_label"
            assert any("{install}" in s for s in client["steps"]), f"{file}: no step with {{install}}"

    def test_says_what_to_do_with_and_without_oauth(self, file, client):
        assert set(client["auth"]) == {"none", "oauth"}, f"{file}: [auth] needs none and oauth"
        assert any("{auth}" in s for s in client["steps"]), f"{file}: no step with {{auth}}"

    def test_every_screenshot_exists(self, file, client):
        folder = files("mcp_concierge").joinpath("clients", file.removesuffix(".toml"))
        for name in re.findall(r"\{screenshot:([^}]+)\}", " ".join(client["steps"])):
            assert folder.joinpath(name).is_file(), f"{file}: missing screenshot {name}"

    def test_has_a_verification_date(self, file, client):
        assert isinstance(client["verified"], datetime.date)
