
import pytest


@pytest.fixture
def cenario_reservas(post, criar_usuario, criar_livro, consulta):
    professor = criar_usuario(
        "Professor Carlos",
        cpf=None,
        tipo_usuario="professor",
    )

    livro = criar_livro(
        "Dom Casmurro",
        quantidade=15,
    )

    resposta = post("/emprestimos/novo", {
        "id_usuario": professor,
        "id_livro": livro,
        "quantidade": 15,
    })

    assert resposta.status_code == 302

    id_emprestimo = consulta(
        "SELECT id_emprestimo FROM emprestimo"
    )[0]["id_emprestimo"]

    usuarios = []
    reservas = []

    for nome in ["Maria Oliveira", "João Souza", "Ana Silva"]:
        usuario = criar_usuario(
            nome,
            cpf=None,
            tipo_usuario="aluno",
        )

        usuarios.append(usuario)

        resposta = post("/emprestimos/reservas", {
            "id_usuario": usuario,
            "id_livro": livro,
        })

        assert resposta.status_code == 302

        reserva = consulta(
            "SELECT id_reserva FROM reserva WHERE id_usuario = ?",
            (usuario,),
        )[0]["id_reserva"]

        reservas.append(reserva)

    return {
        "livro": livro,
        "professor": professor,
        "emprestimo": id_emprestimo,
        "usuarios": usuarios,
        "reservas": reservas,
    }


def devolver(post, cenario, quantidade):
    return post(
        f"/devolucoes/{cenario['emprestimo']}/registrar",
        {"quantidade": quantidade},
    )


def reservas_disponiveis(client, cenario):
    pagina = client.get(
        "/emprestimos/reservas"
    ).get_data(as_text=True)

    return [
        id_reserva
        for id_reserva in cenario["reservas"]
        if f"/emprestimos/reservas/{id_reserva}/retirar" in pagina
    ]


def disponibilidade(client):
    resposta = client.get(
        "/livros/sugestoes",
        query_string={"q": "Dom Casmurro"},
    )

    return resposta.get_json()["itens"][0]["disponiveis"]


# ==========================================================
# FILA DE RESERVAS E DEVOLUÇÕES PARCIAIS
# ==========================================================


def test_emprestimo_multiplo_esgota_estoque(
    client, cenario_reservas
):
    assert disponibilidade(client) == 0

    assert reservas_disponiveis(
        client, cenario_reservas
    ) == []


def test_devolucao_parcial_libera_duas_reservas(
    client, post, consulta, cenario_reservas
):
    cenario = cenario_reservas

    resposta = devolver(post, cenario, 2)

    assert resposta.status_code == 302
    assert disponibilidade(client) == 2

    assert reservas_disponiveis(
        client, cenario
    ) == cenario["reservas"][:2]

    emprestimo = consulta(
        "SELECT * FROM emprestimo WHERE id_emprestimo = ?",
        (cenario["emprestimo"],),
    )[0]

    assert emprestimo["quantidade"] == 15
    assert emprestimo["quantidade_devolvida"] == 2
    assert emprestimo["status"] == "ativo"


def test_nova_devolucao_parcial_libera_terceira_reserva(
    client, post, cenario_reservas
):
    cenario = cenario_reservas

    assert devolver(
        post, cenario, 2
    ).status_code == 302

    assert reservas_disponiveis(
        client, cenario
    ) == cenario["reservas"][:2]

    assert devolver(
        post, cenario, 1
    ).status_code == 302

    assert disponibilidade(client) == 3

    assert reservas_disponiveis(
        client, cenario
    ) == cenario["reservas"]


# ==========================================================
# RETIRADA DE EXEMPLARES RESERVADOS
# ==========================================================


def test_retirada_de_reserva_gera_emprestimo_de_um_exemplar(
    client, post, consulta, cenario_reservas
):
    cenario = cenario_reservas

    assert devolver(
        post, cenario, 2
    ).status_code == 302

    id_reserva = cenario["reservas"][0]

    resposta = post(
        f"/emprestimos/reservas/{id_reserva}/retirar"
    )

    assert resposta.status_code == 302

    reserva = consulta(
        "SELECT status FROM reserva WHERE id_reserva = ?",
        (id_reserva,),
    )[0]

    assert reserva["status"] == "concluida"

    emprestimo = consulta(
        """
        SELECT *
        FROM emprestimo
        WHERE id_usuario = ?
        """,
        (cenario["usuarios"][0],),
    )[0]

    assert emprestimo["quantidade"] == 1
    assert emprestimo["quantidade_devolvida"] == 0
    assert emprestimo["status"] == "ativo"

    assert disponibilidade(client) == 1

    assert reservas_disponiveis(
        client, cenario
    ) == [cenario["reservas"][1]]


def test_retiradas_consumem_apenas_exemplares_disponiveis(
    client, post, consulta, cenario_reservas
):
    cenario = cenario_reservas

    assert devolver(
        post, cenario, 2
    ).status_code == 302

    for id_reserva in cenario["reservas"][:2]:
        resposta = post(
            f"/emprestimos/reservas/{id_reserva}/retirar"
        )

        assert resposta.status_code == 302

    assert disponibilidade(client) == 0

    assert reservas_disponiveis(
        client, cenario
    ) == []

    terceira_reserva = cenario["reservas"][2]

    post(
        f"/emprestimos/reservas/{terceira_reserva}/retirar"
    )

    reserva = consulta(
        "SELECT status FROM reserva WHERE id_reserva = ?",
        (terceira_reserva,),
    )[0]

    assert reserva["status"] == "ativa"

    assert disponibilidade(client) == 0

    assert consulta(
        "SELECT * FROM emprestimo WHERE id_usuario = ?",
        (cenario["usuarios"][2],),
    ) == []

    total = consulta(
        """
        SELECT SUM(
            quantidade - quantidade_devolvida
        ) AS total
        FROM emprestimo
        WHERE status = 'ativo'
        """
    )[0]["total"]

    assert total == 15


def test_retirada_respeita_limite_de_dois_exemplares(
    client, post, criar_livro, consulta, cenario_reservas
):
    cenario = cenario_reservas

    usuario = cenario["usuarios"][0]
    reserva = cenario["reservas"][0]

    outro_livro = criar_livro(
        "1984",
        quantidade=5,
    )

    resposta = post("/emprestimos/novo", {
        "id_usuario": usuario,
        "id_livro": outro_livro,
        "quantidade": 2,
    })

    assert resposta.status_code == 302

    assert devolver(
        post, cenario, 1
    ).status_code == 302

    post(f"/emprestimos/reservas/{reserva}/retirar")

    pagina = client.get(
        "/emprestimos/reservas"
    ).get_data(as_text=True)

    assert "já está com 2 livros emprestados" in pagina

    registro = consulta(
        "SELECT status FROM reserva WHERE id_reserva = ?",
        (reserva,),
    )[0]

    assert registro["status"] == "ativa"

    assert disponibilidade(client) == 1

    emprestimos = consulta(
        "SELECT * FROM emprestimo WHERE id_usuario = ?",
        (usuario,),
    )

    assert len(emprestimos) == 1
    assert emprestimos[0]["quantidade"] == 2
