
from datetime import date, timedelta

import pytest


def realizar_emprestimo(post, id_usuario, id_livro, quantidade):
    return post("/emprestimos/novo", {
        "id_usuario": id_usuario,
        "id_livro": id_livro,
        "quantidade": quantidade,
    })


def devolver(post, id_emprestimo, quantidade):
    return post(
        f"/devolucoes/{id_emprestimo}/registrar",
        {"quantidade": quantidade},
    )


def obter_emprestimo(consulta):
    return consulta("SELECT * FROM emprestimo")[0]


def obter_disponibilidade(client):
    resposta = client.get(
        "/livros/sugestoes",
        query_string={"q": "Dom Casmurro"},
    )
    return resposta.get_json()["itens"][0]["disponiveis"]


# ==========================================================
# EMPRÉSTIMOS DE USUÁRIOS COMUNS
# ==========================================================


@pytest.mark.parametrize(
    "tipo",
    ["aluno", "comunidade", "responsável", None],
)
def test_usuario_comum_pode_emprestar_dois_exemplares(
    post, criar_usuario, criar_livro, consulta, tipo
):
    usuario = criar_usuario(tipo_usuario=tipo)
    livro = criar_livro(quantidade=10)

    resposta = realizar_emprestimo(post, usuario, livro, 2)

    assert resposta.status_code == 302

    registros = consulta("SELECT * FROM emprestimo")

    assert len(registros) == 1
    assert registros[0]["quantidade"] == 2
    assert registros[0]["quantidade_devolvida"] == 0
    assert registros[0]["status"] == "ativo"

    assert registros[0]["data_devolucao_prevista"] == (
        date.today() + timedelta(days=15)
    ).isoformat()


@pytest.mark.parametrize(
    "tipo",
    ["aluno", "comunidade", "responsável", None],
)
def test_usuario_comum_nao_pode_emprestar_tres_exemplares(
    post, criar_usuario, criar_livro, consulta, tipo
):
    usuario = criar_usuario(tipo_usuario=tipo)
    livro = criar_livro(quantidade=10)

    resposta = realizar_emprestimo(post, usuario, livro, 3)

    assert resposta.status_code == 400
    assert consulta("SELECT * FROM emprestimo") == []


def test_usuario_com_um_exemplar_nao_pode_pegar_mais_dois(
    post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario()
    livro = criar_livro(quantidade=10)

    assert realizar_emprestimo(
        post, usuario, livro, 1
    ).status_code == 302

    assert realizar_emprestimo(
        post, usuario, livro, 2
    ).status_code == 400

    registros = consulta("SELECT * FROM emprestimo")

    assert len(registros) == 1
    assert registros[0]["quantidade"] == 1


# ==========================================================
# PROFESSORES E INSTITUIÇÕES
# ==========================================================


@pytest.mark.parametrize(
    "tipo, quantidade",
    [
        ("professor", 15),
        ("instituição", 20),
    ],
)
def test_emprestimo_multiplo_sem_limite(
    post, criar_usuario, criar_livro,
    consulta, tipo, quantidade
):
    usuario = criar_usuario(
        cpf=None,
        tipo_usuario=tipo,
    )

    livro = criar_livro(quantidade=30)

    resposta = realizar_emprestimo(
        post, usuario, livro, quantidade
    )

    assert resposta.status_code == 302

    registros = consulta("SELECT * FROM emprestimo")

    assert len(registros) == 1
    assert registros[0]["quantidade"] == quantidade
    assert registros[0]["quantidade_devolvida"] == 0
    assert registros[0]["status"] == "ativo"

    assert registros[0]["data_devolucao_prevista"] == (
        date.today() + timedelta(days=30)
    ).isoformat()


@pytest.mark.parametrize(
    "tipo",
    ["professor", "instituição"],
)
def test_emprestimo_nao_pode_ultrapassar_estoque(
    post, criar_usuario, criar_livro, consulta, tipo
):
    usuario = criar_usuario(
        cpf=None,
        tipo_usuario=tipo,
    )

    livro = criar_livro(quantidade=10)

    resposta = realizar_emprestimo(
        post, usuario, livro, 15
    )

    assert resposta.status_code == 400
    assert consulta("SELECT * FROM emprestimo") == []


def test_estoque_considera_quantidades_ja_emprestadas(
    client, post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    assert obter_disponibilidade(client) == 5

    assert realizar_emprestimo(
        post, usuario, livro, 6
    ).status_code == 400

    assert obter_disponibilidade(client) == 5
    assert len(consulta("SELECT * FROM emprestimo")) == 1


# ==========================================================
# QUANTIDADES INVÁLIDAS
# ==========================================================


@pytest.mark.parametrize(
    "quantidade",
    [0, -1, "1.5", "abc", ""],
)
def test_emprestimo_rejeita_quantidade_invalida(
    post, criar_usuario, criar_livro,
    consulta, quantidade
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    resposta = realizar_emprestimo(
        post, usuario, livro, quantidade
    )

    assert resposta.status_code == 400
    assert consulta("SELECT * FROM emprestimo") == []


# ==========================================================
# DEVOLUÇÕES PARCIAIS
# ==========================================================


def test_devolucao_parcial_mantem_emprestimo_ativo(
    client, post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    assert obter_disponibilidade(client) == 5

    resposta = devolver(post, id_emprestimo, 5)

    assert resposta.status_code == 302

    emprestimo = obter_emprestimo(consulta)

    assert emprestimo["quantidade"] == 15
    assert emprestimo["quantidade_devolvida"] == 5
    assert emprestimo["status"] == "ativo"
    assert emprestimo["data_devolucao_real"] is None

    assert obter_disponibilidade(client) == 10

    historico = consulta(
        "SELECT * FROM devolucao_emprestimo"
    )

    assert len(historico) == 1
    assert historico[0]["id_emprestimo"] == id_emprestimo
    assert historico[0]["quantidade"] == 5
    assert historico[0]["data_devolucao"] == date.today().isoformat()

    pagina = client.get("/devolucoes").get_data(
        as_text=True
    )

    assert "Parcialmente devolvido" in pagina
    assert 'data-devolucao-pendentes="10"' in pagina


def test_varias_devolucoes_ate_encerrar_emprestimo(
    client, post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    for quantidade in [5, 3, 7]:
        assert devolver(
            post, id_emprestimo, quantidade
        ).status_code == 302

    emprestimo = obter_emprestimo(consulta)

    assert emprestimo["quantidade"] == 15
    assert emprestimo["quantidade_devolvida"] == 15
    assert emprestimo["status"] == "devolvido"

    assert emprestimo["data_devolucao_real"] == (
        date.today().isoformat()
    )

    assert obter_disponibilidade(client) == 20

    historico = consulta(
        """
        SELECT quantidade
        FROM devolucao_emprestimo
        ORDER BY id_devolucao
        """
    )

    assert [linha["quantidade"] for linha in historico] == [
        5, 3, 7
    ]

    assert len(consulta("SELECT * FROM emprestimo")) == 1

    pagina = client.get("/devolucoes").get_data(
        as_text=True
    )

    assert "Nenhum empréstimo ativo no momento." in pagina


def test_devolucao_superior_ao_pendente_e_bloqueada(
    client, post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    assert devolver(
        post, id_emprestimo, 5
    ).status_code == 302

    resposta = devolver(post, id_emprestimo, 11)

    assert resposta.status_code == 302

    emprestimo = obter_emprestimo(consulta)

    assert emprestimo["quantidade_devolvida"] == 5
    assert emprestimo["status"] == "ativo"
    assert obter_disponibilidade(client) == 10

    assert len(
        consulta("SELECT * FROM devolucao_emprestimo")
    ) == 1

    pagina = client.get("/devolucoes").get_data(
        as_text=True
    )

    assert "ultrapassa o total de exemplares pendentes" in pagina


@pytest.mark.parametrize(
    "quantidade",
    [0, -1, "1.5", "abc", ""],
)
def test_devolucao_rejeita_quantidade_invalida(
    client, post, criar_usuario, criar_livro,
    consulta, quantidade
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    resposta = devolver(
        post, id_emprestimo, quantidade
    )

    assert resposta.status_code == 302

    emprestimo = obter_emprestimo(consulta)

    assert emprestimo["quantidade_devolvida"] == 0
    assert emprestimo["status"] == "ativo"
    assert obter_disponibilidade(client) == 5

    assert consulta(
        "SELECT * FROM devolucao_emprestimo"
    ) == []


def test_devolucao_parcial_libera_limite_do_usuario_comum(
    post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario()
    livro = criar_livro(quantidade=10)

    assert realizar_emprestimo(
        post, usuario, livro, 2
    ).status_code == 302

    assert realizar_emprestimo(
        post, usuario, livro, 1
    ).status_code == 400

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    assert devolver(
        post, id_emprestimo, 1
    ).status_code == 302

    assert realizar_emprestimo(
        post, usuario, livro, 1
    ).status_code == 302

    assert realizar_emprestimo(
        post, usuario, livro, 1
    ).status_code == 400

    total = consulta(
        """
        SELECT SUM(quantidade - quantidade_devolvida) AS total
        FROM emprestimo
        WHERE status = 'ativo'
        """
    )[0]["total"]

    assert total == 2


def test_nao_permite_devolver_emprestimo_encerrado(
    post, criar_usuario, criar_livro, consulta
):
    usuario = criar_usuario(tipo_usuario="professor")
    livro = criar_livro(quantidade=20)

    assert realizar_emprestimo(
        post, usuario, livro, 15
    ).status_code == 302

    id_emprestimo = obter_emprestimo(
        consulta
    )["id_emprestimo"]

    assert devolver(
        post, id_emprestimo, 15
    ).status_code == 302

    assert devolver(
        post, id_emprestimo, 1
    ).status_code == 404

    assert len(
        consulta("SELECT * FROM devolucao_emprestimo")
    ) == 1

    assert obter_emprestimo(
        consulta
    )["quantidade_devolvida"] == 15
