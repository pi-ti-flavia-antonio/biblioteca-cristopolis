from ..database import get_db
from ..texto import limpar_isbn, normalizar

POR_PAGINA = 25

CATEGORIAS_PADRAO = [
    "Romance",
    "Ficção Científica",
    "Fantasia",
    "Infantil",
    "Juvenil",
    "Biografia",
    "História",
    "Didático",
    "Poesia",
    "Conto",
    "Autoajuda",
    "Terror",
    "Policial e Suspense",
    "Religião",
    "Ciências",
    "Quadrinhos e HQs",
]

_SELECT_LIVROS = """
    SELECT l.id_livro, l.titulo, l.autor, l.isbn, l.ano_publicacao, l.edicao,
           l.quantidade_total, c.nome AS categoria,
           COALESCE(e.ativos, 0) AS emprestimos_ativos,
           l.quantidade_total - COALESCE(e.ativos, 0) AS quantidade_disponivel
      FROM livro l
      LEFT JOIN categoria c ON c.id_categoria = l.id_categoria
      LEFT JOIN (
            SELECT id_livro,
                   SUM(quantidade - quantidade_devolvida) AS ativos
              FROM emprestimo
             WHERE status = 'ativo'
          GROUP BY id_livro
      ) e ON e.id_livro = l.id_livro
"""


class LivroComEmprestimos(Exception):
    """Livro com empréstimos ou reservas registrados não pode ser excluído."""


def _escapar_like(texto):
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _filtro_busca(termo, categoria=""):
    termo = termo.strip()
    clausulas = []
    parametros = {}

    if termo:
        condicoes = [
            "normalizar(l.titulo) LIKE :texto ESCAPE '\\'",
            "normalizar(l.autor) LIKE :texto ESCAPE '\\'",
        ]
        parametros["texto"] = f"%{_escapar_like(normalizar(termo))}%"

        isbn = limpar_isbn(termo)
        if len(isbn) >= 3:
            condicoes.append("l.isbn LIKE :isbn")
            parametros["isbn"] = f"%{isbn}%"
        clausulas.append("(" + " OR ".join(condicoes) + ")")

    if categoria:
        clausulas.append("l.id_categoria = (SELECT id_categoria FROM categoria WHERE nome = :categoria)")
        parametros["categoria"] = categoria

    if not clausulas:
        return "", {}
    return "WHERE " + " AND ".join(clausulas), parametros


def contar(termo="", categoria=""):
    filtro, parametros = _filtro_busca(termo, categoria)
    return get_db().execute(f"SELECT COUNT(*) FROM livro l {filtro}", parametros).fetchone()[0]


def listar(termo="", pagina=1, categoria=""):
    filtro, parametros = _filtro_busca(termo, categoria)
    parametros = {**parametros, "limite": POR_PAGINA, "offset": (pagina - 1) * POR_PAGINA}
    return get_db().execute(
        f"{_SELECT_LIVROS} {filtro} ORDER BY normalizar(l.titulo), l.id_livro LIMIT :limite OFFSET :offset",
        parametros,
    ).fetchall()


def sugerir(termo, limite=6, somente_esgotados=False):
    """Poucos livros que combinam com o que está sendo digitado, para as sugestões."""
    filtro, parametros = _filtro_busca(termo)
    if not filtro:
        return []
    if somente_esgotados:
        filtro = filtro.replace("WHERE ", "WHERE (", 1) + ") AND (l.quantidade_total - COALESCE(e.ativos, 0)) <= 0"
    return get_db().execute(
        f"{_SELECT_LIVROS} {filtro} ORDER BY normalizar(l.titulo), l.id_livro LIMIT :limite",
        {**parametros, "limite": limite},
    ).fetchall()


def obter(id_livro):
    return get_db().execute(f"{_SELECT_LIVROS} WHERE l.id_livro = ?", (id_livro,)).fetchone()


def buscar_por_isbn(isbn):
    return get_db().execute("SELECT id_livro, titulo FROM livro WHERE isbn = ?", (isbn,)).fetchone()


def nomes_categorias():
    """Categorias padrão (sempre sugeridas) mescladas com as já cadastradas."""
    existentes = {linha["nome"] for linha in get_db().execute("SELECT nome FROM categoria").fetchall()}
    todas = existentes | set(CATEGORIAS_PADRAO)
    return sorted(todas, key=normalizar)


def total_exemplares():
    return get_db().execute("SELECT COALESCE(SUM(quantidade_total), 0) FROM livro").fetchone()[0]


def opcoes_para_emprestimo(termo=""):
    """Livros com disponibilidade, para os formulários de empréstimo e reserva.

    Aceita um termo opcional (título, autor ou ISBN) para filtrar a lista.
    """
    filtro, parametros = _filtro_busca(termo)
    return get_db().execute(
        f"{_SELECT_LIVROS} {filtro} ORDER BY normalizar(l.titulo)", parametros
    ).fetchall()


def contar_emprestimos(id_livro):
    return get_db().execute(
        "SELECT COUNT(*) FROM emprestimo WHERE id_livro = ?", (id_livro,)
    ).fetchone()[0]


def contar_reservas(id_livro):
    return get_db().execute(
        "SELECT COUNT(*) FROM reserva WHERE id_livro = ?", (id_livro,)
    ).fetchone()[0]


def _resolver_categoria(db, nome):
    if not nome:
        return None
    alvo = normalizar(nome)
    for linha in db.execute("SELECT id_categoria, nome FROM categoria"):
        if normalizar(linha["nome"]) == alvo:
            return linha["id_categoria"]
    return db.execute("INSERT INTO categoria (nome) VALUES (?)", (nome,)).lastrowid


def criar(dados):
    db = get_db()
    with db:
        parametros = {**dados, "id_categoria": _resolver_categoria(db, dados["categoria"])}
        cursor = db.execute(
            """
            INSERT INTO livro (titulo, autor, isbn, ano_publicacao, edicao, id_categoria, quantidade_total)
            VALUES (:titulo, :autor, :isbn, :ano_publicacao, :edicao, :id_categoria, :quantidade)
            """,
            parametros,
        )
    return cursor.lastrowid


def atualizar(id_livro, dados):
    db = get_db()
    with db:
        parametros = {
            **dados,
            "id_livro": id_livro,
            "id_categoria": _resolver_categoria(db, dados["categoria"]),
        }
        db.execute(
            """
            UPDATE livro
               SET titulo = :titulo, autor = :autor, isbn = :isbn,
                   ano_publicacao = :ano_publicacao, edicao = :edicao, id_categoria = :id_categoria,
                   quantidade_total = :quantidade
             WHERE id_livro = :id_livro
            """,
            parametros,
        )


def excluir(id_livro):
    if contar_emprestimos(id_livro) > 0 or contar_reservas(id_livro) > 0:
        raise LivroComEmprestimos(id_livro)
    db = get_db()
    with db:
        db.execute("DELETE FROM livro WHERE id_livro = ?", (id_livro,))
