
import sqlite3

import pytest

from app import create_app
from app.database import get_db
from app.emprestimos import repository


@pytest.fixture
def banco_antigo(tmp_path):
    caminho = tmp_path / "biblioteca_antiga.db"

    with sqlite3.connect(caminho) as db:
        db.executescript(
            """
            CREATE TABLE usuario (
                id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cpf TEXT,
                telefone TEXT,
                email TEXT,
                endereco TEXT,
                tipo_usuario TEXT,
                ativo INTEGER NOT NULL DEFAULT 1,
                numero_carteirinha INTEGER,
                cnpj TEXT,
                representante TEXT
            );

            CREATE TABLE livro (
                id_livro INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                autor TEXT NOT NULL,
                isbn TEXT,
                ano_publicacao INTEGER,
                edicao TEXT,
                id_categoria INTEGER REFERENCES categoria(id_categoria)
                    ON DELETE SET NULL,
                quantidade_total INTEGER NOT NULL
                    CHECK (quantidade_total >= 0)
            );

            CREATE TABLE funcionario (
                id_funcionario INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cargo TEXT,
                login TEXT NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL,
                email_recuperacao TEXT
            );

            CREATE TABLE emprestimo (
                id_emprestimo INTEGER PRIMARY KEY AUTOINCREMENT,
                data_emprestimo TEXT NOT NULL,
                data_devolucao_prevista TEXT NOT NULL,
                data_devolucao_real TEXT,
                status TEXT NOT NULL DEFAULT 'ativo'
                    CHECK (status IN ('ativo', 'devolvido')),
                id_usuario INTEGER NOT NULL
                    REFERENCES usuario(id_usuario),
                id_livro INTEGER NOT NULL
                    REFERENCES livro(id_livro) ON DELETE RESTRICT,
                id_funcionario INTEGER
                    REFERENCES funcionario(id_funcionario)
            );

            INSERT INTO usuario (
                id_usuario, nome, tipo_usuario
            )
            VALUES
                (1, 'Maria Oliveira', 'aluno'),
                (2, 'Professor Carlos', 'professor'),
                (3, 'Escola Municipal', 'instituição');

            INSERT INTO livro (
                id_livro, titulo, autor, quantidade_total
            )
            VALUES
                (1, 'Dom Casmurro', 'Machado de Assis', 20);

            INSERT INTO funcionario (
                id_funcionario, nome, login, senha_hash
            )
            VALUES
                (1, 'Bibliotecária', 'teste', 'hash-teste');

            INSERT INTO emprestimo (
                id_emprestimo,
                data_emprestimo,
                data_devolucao_prevista,
                data_devolucao_real,
                status,
                id_usuario,
                id_livro,
                id_funcionario
            )
            VALUES
                (
                    1, '2026-12-01', '2026-12-16',
                    NULL, 'ativo', 1, 1, 1
                ),
                (
                    2, '2026-11-01', '2026-11-16',
                    '2026-11-10', 'devolvido', 1, 1, 1
                ),
                (
                    3, '2026-12-01', '2026-12-31',
                    NULL, 'ativo', 2, 1, 1
                ),
                (
                    4, '2026-12-01', '2026-12-31',
                    NULL, 'ativo', 3, 1, 1
                );

            PRAGMA user_version = 1;
            """
        )

    db.close()

    return caminho


def abrir_sistema(caminho):
    return create_app({
        "TESTING": True,
        "DATABASE": caminho,
        "SECRET_KEY": "teste",
        "ARQUIVO_EMAIL": caminho.parent / "email.json",
        "ARQUIVO_CHAVE": caminho.parent / "chave_backup.key",
    })


def consultar(caminho, sql):
    with sqlite3.connect(caminho) as db:
        db.row_factory = sqlite3.Row
        resultado = [
            dict(linha)
            for linha in db.execute(sql).fetchall()
        ]

    db.close()

    return resultado


# ==========================================================
# MIGRAÇÃO DA ESTRUTURA
# ==========================================================


def test_banco_antigo_nao_possui_novas_colunas(banco_antigo):
    colunas = consultar(
        banco_antigo,
        "PRAGMA table_info(emprestimo)",
    )

    nomes = {coluna["name"] for coluna in colunas}

    assert "quantidade" not in nomes
    assert "quantidade_devolvida" not in nomes


def test_migracao_cria_novas_colunas(banco_antigo):
    abrir_sistema(banco_antigo)

    colunas = consultar(
        banco_antigo,
        "PRAGMA table_info(emprestimo)",
    )

    nomes = {coluna["name"] for coluna in colunas}

    assert "quantidade" in nomes
    assert "quantidade_devolvida" in nomes


def test_migracao_cria_tabela_de_devolucoes(banco_antigo):
    abrir_sistema(banco_antigo)

    tabelas = consultar(
        banco_antigo,
        "SELECT name FROM sqlite_master WHERE type = 'table'",
    )

    nomes = {tabela["name"] for tabela in tabelas}

    assert "devolucao_emprestimo" in nomes


def test_migracao_atualiza_versao_do_banco(banco_antigo):
    abrir_sistema(banco_antigo)

    versao = consultar(
        banco_antigo,
        "PRAGMA user_version",
    )

    assert versao[0]["user_version"] == 3


# ==========================================================
# PRESERVAÇÃO DOS DADOS ANTIGOS
# ==========================================================


def test_migracao_preserva_todos_os_emprestimos(banco_antigo):
    anteriores = consultar(
        banco_antigo,
        "SELECT * FROM emprestimo ORDER BY id_emprestimo",
    )

    abrir_sistema(banco_antigo)

    posteriores = consultar(
        banco_antigo,
        "SELECT * FROM emprestimo ORDER BY id_emprestimo",
    )

    assert len(anteriores) == len(posteriores) == 4

    for anterior, posterior in zip(anteriores, posteriores):
        for coluna, valor in anterior.items():
            assert posterior[coluna] == valor


def test_emprestimos_antigos_recebem_quantidade_um(banco_antigo):
    abrir_sistema(banco_antigo)

    registros = consultar(
        banco_antigo,
        "SELECT quantidade FROM emprestimo",
    )

    assert len(registros) == 4

    assert all(
        linha["quantidade"] == 1
        for linha in registros
    )


def test_emprestimos_ativos_continuam_pendentes(banco_antigo):
    abrir_sistema(banco_antigo)

    registros = consultar(
        banco_antigo,
        """
        SELECT *
        FROM emprestimo
        WHERE status = 'ativo'
        """,
    )

    assert len(registros) == 3

    for linha in registros:
        assert linha["quantidade"] == 1
        assert linha["quantidade_devolvida"] == 0
        assert linha["data_devolucao_real"] is None


def test_emprestimo_antigo_devolvido_permanece_devolvido(
    banco_antigo
):
    abrir_sistema(banco_antigo)

    linha = consultar(
        banco_antigo,
        """
        SELECT *
        FROM emprestimo
        WHERE id_emprestimo = 2
        """,
    )[0]

    assert linha["status"] == "devolvido"
    assert linha["quantidade"] == 1
    assert linha["quantidade_devolvida"] == 1
    assert linha["data_devolucao_real"] == "2026-11-10"


def test_migracao_preserva_usuarios_livros_e_funcionarios(
    banco_antigo
):
    tabelas = ["usuario", "livro", "funcionario"]

    anteriores = {
        tabela: consultar(
            banco_antigo,
            f"SELECT * FROM {tabela}",
        )
        for tabela in tabelas
    }

    abrir_sistema(banco_antigo)

    for tabela in tabelas:
        posteriores = consultar(
            banco_antigo,
            f"SELECT * FROM {tabela}",
        )

        assert posteriores == anteriores[tabela]


# ==========================================================
# ESTOQUE E FUNCIONAMENTO APÓS MIGRAÇÃO
# ==========================================================


def test_estoque_permanece_correto_apos_migracao(banco_antigo):
    app = abrir_sistema(banco_antigo)

    with app.app_context():
        assert repository.livro_disponivel(1) == 17

        assert repository.contar_exemplares_ativos() == 3


def test_emprestimo_antigo_pode_ser_devolvido(banco_antigo):
    app = abrir_sistema(banco_antigo)

    with app.app_context():
        repository.registrar_devolucao(1, quantidade=1)

        emprestimo = repository.obter(1)

        assert emprestimo["status"] == "devolvido"
        assert emprestimo["quantidade_devolvida"] == 1
        assert emprestimo["quantidade_pendente"] == 0

        assert repository.livro_disponivel(1) == 18

        historico = get_db().execute(
            """
            SELECT quantidade
            FROM devolucao_emprestimo
            WHERE id_emprestimo = 1
            """
        ).fetchall()

        assert len(historico) == 1
        assert historico[0]["quantidade"] == 1


def test_banco_migrado_aceita_emprestimos_multiplos(banco_antigo):
    app = abrir_sistema(banco_antigo)

    with app.app_context():
        id_emprestimo, _ = repository.criar(
            2, 1, quantidade=15
        )

        emprestimo = repository.obter(id_emprestimo)

        assert emprestimo["quantidade"] == 15
        assert emprestimo["quantidade_devolvida"] == 0
        assert emprestimo["quantidade_pendente"] == 15

        assert repository.livro_disponivel(1) == 2


# ==========================================================
# REABERTURA E INTEGRIDADE DO BANCO
# ==========================================================


def test_migracao_nao_altera_dados_ao_reabrir(banco_antigo):
    abrir_sistema(banco_antigo)

    primeira_abertura = consultar(
        banco_antigo,
        "SELECT * FROM emprestimo ORDER BY id_emprestimo",
    )

    abrir_sistema(banco_antigo)
    abrir_sistema(banco_antigo)

    outras_aberturas = consultar(
        banco_antigo,
        "SELECT * FROM emprestimo ORDER BY id_emprestimo",
    )

    assert primeira_abertura == outras_aberturas


def test_reabrir_preserva_devolucao_parcial(banco_antigo):
    app = abrir_sistema(banco_antigo)

    with app.app_context():
        id_emprestimo, _ = repository.criar(
            2, 1, quantidade=15
        )

        repository.registrar_devolucao(
            id_emprestimo, quantidade=5
        )

    app = abrir_sistema(banco_antigo)

    with app.app_context():
        emprestimo = repository.obter(id_emprestimo)

        assert emprestimo["quantidade"] == 15
        assert emprestimo["quantidade_devolvida"] == 5
        assert emprestimo["quantidade_pendente"] == 10
        assert emprestimo["status"] == "ativo"

        assert repository.livro_disponivel(1) == 7

        historico = get_db().execute(
            """
            SELECT quantidade
            FROM devolucao_emprestimo
            WHERE id_emprestimo = ?
            """,
            (id_emprestimo,),
        ).fetchall()

        assert len(historico) == 1
        assert historico[0]["quantidade"] == 5


def test_integridade_do_banco_apos_migracao(banco_antigo):
    abrir_sistema(banco_antigo)

    integridade = consultar(
        banco_antigo,
        "PRAGMA integrity_check",
    )

    assert integridade[0]["integrity_check"] == "ok"

    assert consultar(
        banco_antigo,
        "PRAGMA foreign_key_check",
    ) == []



# ==========================================================
# RECUPERAÇÃO DO HISTÓRICO DE DEVOLUÇÕES ANTIGAS
# ==========================================================


def test_migracao_recupera_historico_de_devolucao_antiga(
    banco_antigo
):
    abrir_sistema(banco_antigo)

    historico = consultar(
        banco_antigo,
        "SELECT * FROM devolucao_emprestimo",
    )

    assert len(historico) == 1

    devolucao = historico[0]

    assert devolucao["id_emprestimo"] == 2
    assert devolucao["quantidade"] == 1
    assert devolucao["data_devolucao"] == "2026-11-10"
    assert devolucao["id_funcionario"] is None


def test_migracao_nao_cria_historico_para_emprestimos_ativos(
    banco_antigo
):
    abrir_sistema(banco_antigo)

    historico = consultar(
        banco_antigo,
        """
        SELECT dev.*
        FROM devolucao_emprestimo AS dev
        JOIN emprestimo AS emp
            ON emp.id_emprestimo = dev.id_emprestimo
        WHERE emp.status = 'ativo'
        """,
    )

    assert historico == []


def test_migracao_nao_duplica_historico_ao_reabrir(
    banco_antigo
):
    abrir_sistema(banco_antigo)

    antes = consultar(
        banco_antigo,
        "SELECT * FROM devolucao_emprestimo",
    )

    abrir_sistema(banco_antigo)
    abrir_sistema(banco_antigo)

    depois = consultar(
        banco_antigo,
        "SELECT * FROM devolucao_emprestimo",
    )

    assert len(depois) == 1
    assert antes == depois


def test_migracao_recupera_historico_de_banco_versao_dois(
    banco_antigo
):
    abrir_sistema(banco_antigo)

    with sqlite3.connect(banco_antigo) as db:
        db.execute("DELETE FROM devolucao_emprestimo")
        db.execute("PRAGMA user_version = 2")

    db.close()

    abrir_sistema(banco_antigo)

    historico = consultar(
        banco_antigo,
        "SELECT * FROM devolucao_emprestimo",
    )

    assert len(historico) == 1
    assert historico[0]["id_emprestimo"] == 2
    assert historico[0]["quantidade"] == 1
    assert historico[0]["data_devolucao"] == "2026-11-10"

    versao = consultar(
        banco_antigo,
        "PRAGMA user_version",
    )

    assert versao[0]["user_version"] == 3


def test_migracao_nao_inventa_data_de_devolucao(
    banco_antigo
):
    with sqlite3.connect(banco_antigo) as db:
        db.execute(
            """
            UPDATE emprestimo
            SET data_devolucao_real = NULL
            WHERE id_emprestimo = 2
            """
        )

    db.close()

    abrir_sistema(banco_antigo)

    historico = consultar(
        banco_antigo,
        "SELECT * FROM devolucao_emprestimo",
    )

    assert historico == []

    emprestimo = consultar(
        banco_antigo,
        """
        SELECT *
        FROM emprestimo
        WHERE id_emprestimo = 2
        """,
    )[0]

    assert emprestimo["status"] == "devolvido"
    assert emprestimo["quantidade_devolvida"] == 1
    assert emprestimo["data_devolucao_real"] is None
