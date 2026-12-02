import re

from app.versao import VERSAO


def test_versao_no_formato_combinado():
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSAO)


def test_menu_mostra_a_versao(client):
    assert f"Versão {VERSAO}" in client.get("/").get_data(as_text=True)


def test_changelog_registra_a_versao_atual():
    from pathlib import Path

    assert f"## {VERSAO}" in (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text(encoding="utf-8")
