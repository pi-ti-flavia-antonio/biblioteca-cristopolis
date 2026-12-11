from datetime import date, timedelta

from ..database import get_db
from ..texto import normalizar
from ..usuarios.validacao import TIPO_INSTITUICAO

POR_PAGINA = 25
PRAZO_PADRAO_DIAS = 15
LIMITE_EMPRESTIMOS_POR_PESSOA = 2

# Professores e instituições pegam quantos livros precisarem e têm prazo maior para devolver.
PRAZO_ESTENDIDO_DIAS = 30
TIPOS_COM_CONDICAO_ESPECIAL = ("professor", TIPO_INSTITUICAO)

_SELECT_EMPRESTIMOS = """
    SELECT emp.id_emprestimo,
           emp.id_livro,
           emp.data_emprestimo,
           emp.data_devolucao_prevista,
           emp.data_devolucao_real,
           emp.status,
           emp.quantidade,
           emp.quantidade_devolvida,
           (emp.quantidade - emp.quantidade_devolvida)
               AS quantidade_pendente,
           l.titulo AS livro_titulo,
           l.autor AS livro_autor,
           u.nome AS usuario_nome,
           u.telefone AS usuario_telefone,
           (emp.status = 'ativo'
            AND date(emp.data_devolucao_prevista) < date('now'))
               AS atrasado
      FROM emprestimo emp
      JOIN livro l ON l.id_livro = emp.id_livro
      JOIN usuario u ON u.id_usuario = emp.id_usuario
"""


class LivroIndisponivel(Exception):
    """O livro não tem exemplares disponíveis no momento."""


class UsuarioInativo(Exception):
    """O usuário não existe ou está inativo e não pode pegar livros nem reservar."""


class UsuarioComPendencia(Exception):
    """O usuário já está com o máximo de livros emprestados ao mesmo tempo."""

class QuantidadeInvalida(Exception):
    """A quantidade de exemplares informada é inválida."""

class EmprestimoInvalido(Exception):
    """O empréstimo não existe ou já foi devolvido."""


def _escapar_like(texto):
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _filtro_busca(termo, apenas_ativos=False):
    termo = termo.strip()
    condicoes = ["emp.status = 'ativo'"] if apenas_ativos else []
    parametros = {}

    if termo:
        parametros["texto"] = f"%{_escapar_like(normalizar(termo))}%"
        busca = (
            "(normalizar(l.titulo) LIKE :texto ESCAPE '\\' "
            "OR normalizar(u.nome) LIKE :texto ESCAPE '\\')"
        )
        condicoes.append(busca)

    if not condicoes:
        return "", {}
    return "WHERE " + " AND ".join(condicoes), parametros


def sugerir(termo, apenas_ativos=False, limite=6):
    """Livros e usuários que aparecem em empréstimos e combinam com o que está sendo digitado."""
    termo = termo.strip()
    if not termo:
        return []
    ativo = "emp.status = 'ativo' AND " if apenas_ativos else ""
    parametros = {"texto": f"%{_escapar_like(normalizar(termo))}%", "limite": max(limite // 2, 1)}
    db = get_db()
    livros = db.execute(
        f"SELECT DISTINCT l.titulo AS titulo, l.autor AS subtitulo FROM emprestimo emp "
        f"JOIN livro l ON l.id_livro = emp.id_livro "
        f"WHERE {ativo}normalizar(l.titulo) LIKE :texto ESCAPE '\\' ORDER BY normalizar(l.titulo) LIMIT :limite",
        parametros,
    ).fetchall()
    usuarios = db.execute(
        f"SELECT DISTINCT u.nome AS titulo FROM emprestimo emp "
        f"JOIN usuario u ON u.id_usuario = emp.id_usuario "
        f"WHERE {ativo}normalizar(u.nome) LIKE :texto ESCAPE '\\' ORDER BY normalizar(u.nome) LIMIT :limite",
        parametros,
    ).fetchall()
    return (
        [{"titulo": l["titulo"], "subtitulo": l["subtitulo"], "rotulo": "Livro"} for l in livros]
        + [{"titulo": u["titulo"], "subtitulo": "", "rotulo": "Usuário"} for u in usuarios]
    )


def contar(termo=""):
    filtro, parametros = _filtro_busca(termo)
    return get_db().execute(
        f"SELECT COUNT(*) FROM emprestimo emp JOIN livro l ON l.id_livro = emp.id_livro "
        f"JOIN usuario u ON u.id_usuario = emp.id_usuario {filtro}",
        parametros,
    ).fetchone()[0]


def listar(termo="", pagina=1):
    filtro, parametros = _filtro_busca(termo)
    parametros = {**parametros, "limite": POR_PAGINA, "offset": (pagina - 1) * POR_PAGINA}
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} {filtro} "
        f"ORDER BY emp.data_emprestimo DESC, emp.id_emprestimo DESC LIMIT :limite OFFSET :offset",
        parametros,
    ).fetchall()


def contar_ativos_busca(termo=""):
    filtro, parametros = _filtro_busca(termo, apenas_ativos=True)
    return get_db().execute(
        f"SELECT COUNT(*) FROM emprestimo emp JOIN livro l ON l.id_livro = emp.id_livro "
        f"JOIN usuario u ON u.id_usuario = emp.id_usuario {filtro}",
        parametros,
    ).fetchone()[0]


def listar_ativos(termo="", pagina=1):
    filtro, parametros = _filtro_busca(termo, apenas_ativos=True)
    parametros = {**parametros, "limite": POR_PAGINA, "offset": (pagina - 1) * POR_PAGINA}
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} {filtro} "
        f"ORDER BY emp.data_devolucao_prevista, emp.id_emprestimo LIMIT :limite OFFSET :offset",
        parametros,
    ).fetchall()


def obter(id_emprestimo):
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} WHERE emp.id_emprestimo = ?", (id_emprestimo,)
    ).fetchone()


def registrar_devolucao(id_emprestimo, quantidade=1):
    if type(quantidade) is not int or quantidade <= 0:
        raise QuantidadeInvalida(quantidade)

    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        emprestimo = obter(id_emprestimo)

        if emprestimo is None or emprestimo["status"] != "ativo":
            raise EmprestimoInvalido(id_emprestimo)

        quantidade_pendente = emprestimo["quantidade_pendente"]

        if quantidade > quantidade_pendente:
            raise QuantidadeInvalida(quantidade)

        hoje = date.today()

        prevista = date.fromisoformat(
            emprestimo["data_devolucao_prevista"]
        )

        dias_atraso = max((hoje - prevista).days, 0)

        total_devolvido = (
            emprestimo["quantidade_devolvida"] + quantidade
        )

        restante = emprestimo["quantidade"] - total_devolvido

        status = "devolvido" if restante == 0 else "ativo"

        data_devolucao_real = (
            hoje.isoformat() if restante == 0 else None
        )

        db.execute(
            """
            UPDATE emprestimo
               SET quantidade_devolvida = ?,
                   status = ?,
                   data_devolucao_real = ?
             WHERE id_emprestimo = ?
            """,
            (
                total_devolvido,
                status,
                data_devolucao_real,
                id_emprestimo,
            ),
        )

        db.execute(
            """
            INSERT INTO devolucao_emprestimo (
                id_emprestimo,
                data_devolucao,
                quantidade
            )
            VALUES (?, ?, ?)
            """,
            (
                id_emprestimo,
                hoje.isoformat(),
                quantidade,
            ),
        )

        db.execute(
            """
            UPDATE reserva
               SET aviso_visto = 0
             WHERE id_livro = ?
               AND status = 'ativa'
            """,
            (emprestimo["id_livro"],),
        )

    return {
        "id_livro": emprestimo["id_livro"],
        "livro_titulo": emprestimo["livro_titulo"],
        "usuario_nome": emprestimo["usuario_nome"],
        "dias_atraso": dias_atraso,
        "quantidade_devolvida": quantidade,
        "total_devolvido": total_devolvido,
        "quantidade_pendente": restante,
        "status": status,
    }

def recentes(limite=5):
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} WHERE emp.status = 'ativo' "
        f"ORDER BY emp.data_devolucao_prevista LIMIT :limite",
        {"limite": limite},
    ).fetchall()


def contar_ativos():
    return get_db().execute("SELECT COUNT(*) FROM emprestimo WHERE status = 'ativo'").fetchone()[0]

def contar_exemplares_ativos():
    """Total de exemplares atualmente emprestados."""
    return get_db().execute(
        """
        SELECT COALESCE(
            SUM(quantidade - quantidade_devolvida), 0
        )
        FROM emprestimo
        WHERE status = 'ativo'
        """
    ).fetchone()[0]


def contar_atrasados():
    return get_db().execute(
        "SELECT COUNT(*) FROM emprestimo "
        "WHERE status = 'ativo' AND date(data_devolucao_prevista) < date('now')"
    ).fetchone()[0]

def contar_exemplares_atrasados():
    """Total de exemplares pendentes com devolução atrasada."""
    return get_db().execute(
        """
        SELECT COALESCE(
            SUM(quantidade - quantidade_devolvida), 0
        )
        FROM emprestimo
        WHERE status = 'ativo'
          AND date(data_devolucao_prevista) < date('now')
        """
    ).fetchone()[0]


def listar_atrasados(pagina=1):
    parametros = {"limite": POR_PAGINA, "offset": (pagina - 1) * POR_PAGINA}
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} WHERE emp.status = 'ativo' "
        f"AND date(emp.data_devolucao_prevista) < date('now') "
        f"ORDER BY emp.data_devolucao_prevista LIMIT :limite OFFSET :offset",
        parametros,
    ).fetchall()


def contar_por_periodo(data_inicio, data_fim):
    return get_db().execute(
        "SELECT COUNT(*) FROM emprestimo emp "
        "WHERE date(emp.data_emprestimo) BETWEEN :inicio AND :fim",
        {"inicio": data_inicio.isoformat(), "fim": data_fim.isoformat()},
    ).fetchone()[0]

def resumo_exemplares_por_periodo(data_inicio, data_fim):
    """Situação atual dos exemplares emprestados no período."""
    linha = get_db().execute(
        """
        SELECT
            COALESCE(SUM(quantidade), 0)
                AS total_emprestados,

            COALESCE(SUM(quantidade_devolvida), 0)
                AS total_devolvidos,

            COALESCE(
                SUM(quantidade - quantidade_devolvida), 0
            ) AS total_pendentes,

            COALESCE(
                SUM(
                    CASE
                        WHEN status = 'ativo'
                         AND date(data_devolucao_prevista) < date('now')
                        THEN quantidade - quantidade_devolvida
                        ELSE 0
                    END
                ), 0
            ) AS total_atrasados

        FROM emprestimo
        WHERE date(data_emprestimo) BETWEEN :inicio AND :fim
        """,
        {
            "inicio": data_inicio.isoformat(),
            "fim": data_fim.isoformat(),
        },
    ).fetchone()

    return dict(linha)


def listar_por_periodo(data_inicio, data_fim, pagina=1):
    parametros = {
        "inicio": data_inicio.isoformat(),
        "fim": data_fim.isoformat(),
        "limite": POR_PAGINA,
        "offset": (pagina - 1) * POR_PAGINA,
    }
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} WHERE date(emp.data_emprestimo) BETWEEN :inicio AND :fim "
        f"ORDER BY emp.data_emprestimo DESC, emp.id_emprestimo DESC LIMIT :limite OFFSET :offset",
        parametros,
    ).fetchall()


def listar_por_periodo_completo(data_inicio, data_fim):
    """Todos os empréstimos do período, sem paginação (para o PDF do relatório)."""
    return get_db().execute(
        f"{_SELECT_EMPRESTIMOS} WHERE date(emp.data_emprestimo) BETWEEN :inicio AND :fim "
        f"ORDER BY emp.data_emprestimo DESC, emp.id_emprestimo DESC",
        {"inicio": data_inicio.isoformat(), "fim": data_fim.isoformat()},
    ).fetchall()


def contar_por_categoria(data_inicio, data_fim):
    """Quantidade de exemplares emprestados por categoria."""
    return get_db().execute(
        """
        SELECT
            COALESCE(c.nome, 'Sem categoria') AS categoria,
            SUM(emp.quantidade) AS total

        FROM emprestimo emp
        JOIN livro l ON l.id_livro = emp.id_livro
        LEFT JOIN categoria c ON c.id_categoria = l.id_categoria

        WHERE date(emp.data_emprestimo) BETWEEN :inicio AND :fim

        GROUP BY categoria
        ORDER BY total DESC, normalizar(categoria)
        """,
        {
            "inicio": data_inicio.isoformat(),
            "fim": data_fim.isoformat(),
        },
    ).fetchall()


def livro_disponivel(id_livro):
    linha = get_db().execute(
        """
        SELECT l.quantidade_total - COALESCE((
            SELECT SUM(quantidade - quantidade_devolvida)
              FROM emprestimo
             WHERE id_livro = l.id_livro
               AND status = 'ativo'
        ), 0) AS disponivel
          FROM livro l
         WHERE l.id_livro = ?
        """,
        (id_livro,),
    ).fetchone()

    return linha["disponivel"] if linha else None


def usuario_ativo(id_usuario):
    linha = get_db().execute("SELECT ativo FROM usuario WHERE id_usuario = ?", (id_usuario,)).fetchone()
    return bool(linha and linha["ativo"])


def tem_condicao_especial(id_usuario):
    """Professor ou instituição: sem limite de livros e com prazo maior."""
    linha = get_db().execute("SELECT tipo_usuario FROM usuario WHERE id_usuario = ?", (id_usuario,)).fetchone()
    return bool(linha and linha["tipo_usuario"] in TIPOS_COM_CONDICAO_ESPECIAL)


def prazo_em_dias(id_usuario):
    return PRAZO_ESTENDIDO_DIAS if tem_condicao_especial(id_usuario) else PRAZO_PADRAO_DIAS


def usuario_no_limite(id_usuario, quantidade=1):
    if tem_condicao_especial(id_usuario):
        return False

    linha = get_db().execute(
        """
        SELECT COALESCE(
            SUM(quantidade - quantidade_devolvida), 0
        )
        FROM emprestimo
        WHERE id_usuario = ?
          AND status = 'ativo'
        """,
        (id_usuario,),
    ).fetchone()

    return (
        linha[0] + quantidade
        > LIMITE_EMPRESTIMOS_POR_PESSOA
    )


def criar(id_usuario, id_livro, quantidade=1):
    if type(quantidade) is not int or quantidade <= 0:
        raise QuantidadeInvalida(quantidade)

    db = get_db()

    with db:
        db.execute("BEGIN IMMEDIATE")

        if not usuario_ativo(id_usuario):
            raise UsuarioInativo(id_usuario)

        disponivel = livro_disponivel(id_livro)

        if disponivel is None or disponivel < quantidade:
            raise LivroIndisponivel(id_livro)

        if usuario_no_limite(id_usuario, quantidade):
            raise UsuarioComPendencia(id_usuario)

        hoje = date.today()

        prevista = hoje + timedelta(
            days=prazo_em_dias(id_usuario)
        )

        cursor = db.execute(
            """
            INSERT INTO emprestimo (
                data_emprestimo,
                data_devolucao_prevista,
                status,
                id_usuario,
                id_livro,
                quantidade,
                quantidade_devolvida
            )
            VALUES (?, ?, 'ativo', ?, ?, ?, 0)
            """,
            (
                hoje.isoformat(),
                prevista.isoformat(),
                id_usuario,
                id_livro,
                quantidade,
            ),
        )

        id_emprestimo = cursor.lastrowid

    return id_emprestimo, prevista