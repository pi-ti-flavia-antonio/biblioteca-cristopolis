"""Cadastro de instituição: CNPJ opcional e representante no lugar do CPF, e empréstimos sem limite."""
import sqlite3

import pytest

from app import create_app
from app.database import get_db
from app.texto import cnpj_valido, formatar_cnpj, limpar_cnpj, mascarar_cnpj
from tests.test_usuarios import USUARIO_VALIDO

CNPJ = "11.222.333/0001-81"
CNPJ_OCULTO = "**.***.***/****-81"
CNPJ_COM_LETRAS = "12.ABC.345/01DE-35"


def html(resposta):
    return resposta.get_data(as_text=True)


def _instituicao(**extra):
    return {**USUARIO_VALIDO, "tipo_usuario": "instituição", "nome": "Escola Municipal", "cpf": "",
            "cnpj": CNPJ, "representante": "Joana Prado", **extra}


def _gravado(consulta):
    return dict(consulta("SELECT nome, cpf, cnpj, representante, tipo_usuario FROM usuario")[0])


@pytest.mark.parametrize("cnpj", ["11222333000181", "12ABC34501DE35"])
def test_cnpj_valido_com_numeros_e_com_letras(cnpj):
    assert cnpj_valido(cnpj)


@pytest.mark.parametrize("cnpj", ["11222333000182", "12ABC34501DE36", "00000000000000", "1122233300018", "112223330001811",
                                  "12ABC34501DEXY", "1122233300018Á", ""])
def test_cnpj_invalido(cnpj):
    assert not cnpj_valido(cnpj)


def test_limpar_e_formatar_cnpj():
    assert limpar_cnpj(" 12.abc.345/01de-35 ") == "12ABC34501DE35"
    assert formatar_cnpj("11222333000181") == CNPJ


@pytest.mark.parametrize("cnpj", [CNPJ, CNPJ_COM_LETRAS])
def test_cadastra_instituicao_com_cnpj_e_representante(post, consulta, cnpj):
    assert post("/usuarios/novo", _instituicao(cnpj=cnpj)).status_code == 302

    assert _gravado(consulta) == {"nome": "Escola Municipal", "cpf": None, "cnpj": limpar_cnpj(cnpj),
                                  "representante": "Joana Prado", "tipo_usuario": "instituição"}


def test_cnpj_e_representante_sao_opcionais(post, consulta):
    assert post("/usuarios/novo", _instituicao(cnpj="", representante="")).status_code == 302

    gravado = _gravado(consulta)
    assert gravado["cnpj"] is None and gravado["representante"] is None


def test_cnpj_errado_e_recusado(post, consulta):
    resposta = post("/usuarios/novo", _instituicao(cnpj="11.222.333/0001-99"))

    assert resposta.status_code == 400
    assert "Informe um CNPJ válido" in html(resposta)
    assert consulta("SELECT COUNT(*) AS n FROM usuario")[0]["n"] == 0


def test_instituicao_nao_guarda_cpf(post, consulta):
    post("/usuarios/novo", _instituicao(cpf="12345678909"))

    assert _gravado(consulta)["cpf"] is None


def test_pessoa_nao_guarda_cnpj_nem_representante(post, consulta):
    post("/usuarios/novo", {**USUARIO_VALIDO, "cnpj": CNPJ, "representante": "Alguém"})

    gravado = _gravado(consulta)
    assert gravado["cnpj"] is None and gravado["representante"] is None


def test_cnpj_repetido_e_recusado(post, consulta):
    post("/usuarios/novo", _instituicao())

    resposta = post("/usuarios/novo", _instituicao(nome="Outra Escola"))

    assert resposta.status_code == 400
    assert "Este CNPJ já é de Escola Municipal." in html(resposta)


def test_editar_a_propria_instituicao_mantem_o_cnpj(post, consulta):
    post("/usuarios/novo", _instituicao())
    id_usuario = consulta("SELECT id_usuario FROM usuario")[0]["id_usuario"]

    resposta = post(f"/usuarios/{id_usuario}/editar", _instituicao(representante="Carlos Nunes", carteirinha_modo="manual",
                                                                    numero_carteirinha="11047"))

    assert resposta.status_code == 302
    assert _gravado(consulta)["representante"] == "Carlos Nunes"


def test_mostra_cnpj_e_representante_na_pagina_na_lista_e_na_busca(post, client, consulta):
    post("/usuarios/novo", _instituicao())
    id_usuario = consulta("SELECT id_usuario FROM usuario")[0]["id_usuario"]

    for url in (f"/usuarios/{id_usuario}", "/usuarios", "/usuarios?q=joana", "/usuarios?q=11222333", f"/usuarios?q={CNPJ}"):
        pagina = html(client.get(url))
        assert CNPJ_OCULTO in pagina and "Joana Prado" in pagina, url
    sugestao = client.get("/usuarios/sugestoes?q=escola").get_json()["itens"][0]["subtitulo"]
    assert f"CNPJ {CNPJ_OCULTO}" in sugestao and "Representante: Joana Prado" in sugestao


def test_formulario_troca_cpf_por_cnpj_conforme_o_tipo(post, client, consulta):
    novo = html(client.get("/usuarios/novo"))
    assert "<div data-so-instituicao hidden>" in novo and "<div data-so-pessoa>" in novo
    post("/usuarios/novo", _instituicao())
    id_usuario = consulta("SELECT id_usuario FROM usuario")[0]["id_usuario"]

    editar = html(client.get(f"/usuarios/{id_usuario}/editar"))

    assert "<div data-so-instituicao>" in editar and "<div data-so-pessoa hidden>" in editar
    assert "Nome da instituição" in editar and CNPJ in editar


def test_banco_antigo_ganha_cnpj_e_representante(tmp_path):
    banco = tmp_path / "antigo.db"
    with sqlite3.connect(banco) as con:
        con.execute(
            "CREATE TABLE usuario (id_usuario INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, cpf TEXT, "
            "telefone TEXT, email TEXT, endereco TEXT, tipo_usuario TEXT, ativo INTEGER NOT NULL DEFAULT 1)"
        )
        con.execute("INSERT INTO usuario (nome) VALUES ('Antigo')")
    app = create_app({"TESTING": True, "DATABASE": banco, "SECRET_KEY": "teste"})

    with app.app_context():
        db = get_db()
        assert tuple(db.execute("SELECT nome, cnpj, representante FROM usuario").fetchone()) == ("Antigo", None, None)
        with db:
            db.execute("INSERT INTO usuario (nome, cnpj) VALUES ('A', '11222333000181')")
        with pytest.raises(sqlite3.IntegrityError), db:
            db.execute("INSERT INTO usuario (nome, cnpj) VALUES ('B', '11222333000181')")


def test_mascarar_cnpj_mostra_so_os_dois_ultimos():
    assert mascarar_cnpj("11222333000181") == CNPJ_OCULTO
    assert mascarar_cnpj("12ABC34501DE35") == "**.***.***/****-35"
    assert mascarar_cnpj(None) == "" and mascarar_cnpj("123") == "***"


def test_cnpj_inteiro_nao_aparece_fora_da_edicao(post, client, consulta, criar_livro):
    post("/usuarios/novo", _instituicao())
    id_usuario = consulta("SELECT id_usuario FROM usuario")[0]["id_usuario"]
    id_livro = criar_livro("Iracema", quantidade=1)

    urls = ("/usuarios", f"/usuarios/{id_usuario}", f"/usuarios/{id_usuario}/excluir", "/usuarios/sugestoes?q=escola",
            f"/emprestimos/novo?id_usuario={id_usuario}", f"/emprestimos/novo?id_usuario={id_usuario}&id_livro={id_livro}")
    for url in urls:
        texto = html(client.get(url))
        assert CNPJ not in texto and "11222333000181" not in texto, url
    assert CNPJ in html(client.get(f"/usuarios/{id_usuario}/editar"))


def test_formulario_diz_que_o_representante_nao_precisa_ser_o_legal(client):
    assert "Não precisa ser o representante legal." in html(client.get("/usuarios/novo"))
