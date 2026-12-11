import math

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for

from . import repository, reservas_repository
from ..livros import repository as livros_repository
from ..usuarios import repository as usuarios_repository

emprestimos_bp = Blueprint("emprestimos", __name__, url_prefix="/emprestimos")


def _formulario(erros=None, id_usuario=None, id_livro=None, quantidade=1):
    resposta = render_template(
        "emprestimos/formulario.html",
        aba="cadastrar",
        erros=erros or {},
        usuario=usuarios_repository.obter(id_usuario) if id_usuario else None,
        livro=livros_repository.obter(id_livro) if id_livro else None,
        prazo_dias=repository.PRAZO_PADRAO_DIAS,
        prazo_estendido_dias=repository.PRAZO_ESTENDIDO_DIAS,
        quantidade=quantidade,
    )
    return resposta, (400 if erros else 200)


@emprestimos_bp.get("/sugestoes")
def sugestoes():
    termo = request.args.get("q", "").strip()
    apenas_ativos = request.args.get("ativos") == "1"
    return jsonify(itens=repository.sugerir(termo, apenas_ativos=apenas_ativos))


@emprestimos_bp.get("")
def consultar():
    termo = request.args.get("q", "").strip()
    total = repository.contar(termo)
    total_paginas = max(math.ceil(total / repository.POR_PAGINA), 1)
    pagina = min(max(request.args.get("pagina", 1, type=int), 1), total_paginas)

    return render_template(
        "emprestimos/consultar.html",
        aba="consultar",
        termo=termo,
        emprestimos=repository.listar(termo, pagina),
        total=total,
        pagina=pagina,
        total_paginas=total_paginas,
        inicio=(pagina - 1) * repository.POR_PAGINA + 1 if total else 0,
        fim=min(pagina * repository.POR_PAGINA, total),
    )


@emprestimos_bp.route("/novo", methods=["GET", "POST"])
def cadastrar():
    if request.method == "GET":
        return _formulario(
            id_usuario=request.args.get("id_usuario", type=int),
            id_livro=request.args.get("id_livro", type=int),
        )

    id_usuario = request.form.get("id_usuario", type=int)
    id_livro = request.form.get("id_livro", type=int)

    quantidade_texto = request.form.get("quantidade", "1")

    try:
        quantidade = int(quantidade_texto)
    except ValueError:
        quantidade = 0

    erros = {}

    if not id_usuario:
        erros["id_usuario"] = "Selecione o usuário."

    if not id_livro:
        erros["id_livro"] = "Selecione o livro."

    if quantidade <= 0:
        erros["quantidade"] = "Informe uma quantidade válida."

    if erros:
        return _formulario(
            erros, id_usuario, id_livro, quantidade
        )

    try:
        _, prevista = repository.criar(
            id_usuario,
            id_livro,
            quantidade=quantidade,
        )

    except repository.QuantidadeInvalida:
        erros["quantidade"] = (
            "Informe uma quantidade válida."
        )

    except repository.LivroIndisponivel:
        if quantidade == 1:
            erros["id_livro"] = (
                "Este livro não tem exemplares disponíveis no momento."
            )
        else:
            erros["id_livro"] = (
                "Não há exemplares suficientes para a quantidade solicitada."
            )

    except repository.UsuarioComPendencia:
        limite = repository.LIMITE_EMPRESTIMOS_POR_PESSOA

        if quantidade == 1:
            erros["id_usuario"] = (
                f"Este usuário já está com {limite} livros emprestados "
                "e precisa devolver um antes de pegar outro."
            )
        else:
            erros["id_usuario"] = (
                f"A quantidade solicitada ultrapassa o limite de "
                f"{limite} livros emprestados simultaneamente."
            )

    except repository.UsuarioInativo:
        erros["id_usuario"] = (
            "Este usuário está inativo. Reative o cadastro dele "
            "na lista de usuários para registrar empréstimos e reservas."
        )

    if erros:
        return _formulario(
            erros, id_usuario, id_livro, quantidade
        )

    if quantidade == 1:
        flash(
            f"Empréstimo registrado. Devolução prevista para "
            f"{prevista.strftime('%d/%m/%Y')}.",
            "success",
        )
    else:
        flash(
            f"Empréstimo de {quantidade} exemplares registrado. "
            f"Devolução prevista para {prevista.strftime('%d/%m/%Y')}.",
            "success",
        )

    return redirect(url_for("emprestimos.cadastrar"))


def _reservas(erros=None, id_usuario=None, id_livro=None):
    reservas = reservas_repository.listar_ativas()
    reservas_repository.marcar_avisos_como_vistos()
    resposta = render_template(
        "emprestimos/reservas.html",
        aba="reservas",
        erros=erros or {},
        usuario=usuarios_repository.obter(id_usuario) if id_usuario else None,
        livro=livros_repository.obter(id_livro) if id_livro else None,
        reservas=reservas,
        prontas=[r for r in reservas if r["disponivel_para_retirada"]],
        total=len(reservas),
    )
    return resposta, (400 if erros else 200)


@emprestimos_bp.route("/reservas", methods=["GET", "POST"])
def reservas():
    if request.method == "GET":
        return _reservas()

    id_usuario = request.form.get("id_usuario", type=int)
    id_livro = request.form.get("id_livro", type=int)

    erros = {}
    if not id_usuario:
        erros["id_usuario"] = "Selecione o usuário."
    if not id_livro:
        erros["id_livro"] = "Selecione o livro."
    if erros:
        return _reservas(erros, id_usuario, id_livro)

    try:
        reservas_repository.criar(id_usuario, id_livro)
    except reservas_repository.LivroComExemplarDisponivel:
        erros["id_livro"] = "Este livro já tem exemplar disponível. Registre um empréstimo em vez de uma reserva."
        return _reservas(erros, id_usuario, id_livro)
    except reservas_repository.ReservaDuplicada:
        erros["id_usuario"] = "Este usuário já tem uma reserva ativa para este livro."
        return _reservas(erros, id_usuario, id_livro)
    except repository.UsuarioInativo:
        erros["id_usuario"] = "Este usuário está inativo. Reative o cadastro dele na lista de usuários para registrar empréstimos e reservas."
        return _reservas(erros, id_usuario, id_livro)

    flash("Reserva registrada.", "success")
    return redirect(url_for("emprestimos.reservas"))


@emprestimos_bp.post("/reservas/<int:id_reserva>/cancelar")
def reservas_cancelar(id_reserva):
    try:
        reservas_repository.cancelar(id_reserva)
    except reservas_repository.ReservaInvalida:
        abort(404)

    flash("Reserva cancelada.", "success")
    return redirect(url_for("emprestimos.reservas"))


@emprestimos_bp.post("/reservas/<int:id_reserva>/retirar")
def reservas_retirar(id_reserva):
    try:
        prevista = reservas_repository.retirar(id_reserva)
    except reservas_repository.ReservaInvalida:
        abort(404)
    except repository.LivroIndisponivel:
        flash("Este livro não tem exemplar disponível agora.", "error")
        return redirect(url_for("emprestimos.reservas"))
    except repository.UsuarioComPendencia:
        flash(f"Este usuário já está com {repository.LIMITE_EMPRESTIMOS_POR_PESSOA} livros emprestados e precisa devolver um antes de pegar outro.", "error")
        return redirect(url_for("emprestimos.reservas"))
    except repository.UsuarioInativo:
        flash("Este usuário está inativo. Reative o cadastro dele na lista de usuários.", "error")
        return redirect(url_for("emprestimos.reservas"))

    flash(f"Empréstimo registrado a partir da reserva. Devolução prevista para {prevista.strftime('%d/%m/%Y')}.", "success")
    return redirect(url_for("emprestimos.reservas"))
