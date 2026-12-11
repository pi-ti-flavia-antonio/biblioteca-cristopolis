import math

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..emprestimos import repository as emprestimos
from ..emprestimos import reservas_repository
from ..texto import formatar_telefone

devolucoes_bp = Blueprint("devolucoes", __name__, url_prefix="/devolucoes")


@devolucoes_bp.get("")
def consultar():
    termo = request.args.get("q", "").strip()
    total = emprestimos.contar_ativos_busca(termo)
    total_paginas = max(math.ceil(total / emprestimos.POR_PAGINA), 1)
    pagina = min(max(request.args.get("pagina", 1, type=int), 1), total_paginas)

    return render_template(
        "devolucoes/consultar.html",
        termo=termo,
        emprestimos=emprestimos.listar_ativos(termo, pagina),
        total=total,
        pagina=pagina,
        total_paginas=total_paginas,
        inicio=(pagina - 1) * emprestimos.POR_PAGINA + 1 if total else 0,
        fim=min(pagina * emprestimos.POR_PAGINA, total),
    )


@devolucoes_bp.post("/<int:id_emprestimo>/registrar")
def registrar(id_emprestimo):

    quantidade_texto = request.form.get("quantidade", "1")

    try:
        quantidade = int(quantidade_texto)
    except ValueError:
        quantidade = 0

    if quantidade <= 0:
        flash("Informe uma quantidade válida para devolução.", "error")
        return redirect(url_for("devolucoes.consultar"))

    try:
        resultado = emprestimos.registrar_devolucao(
            id_emprestimo,
            quantidade=quantidade,
        )

    except emprestimos.EmprestimoInvalido:
        abort(404)

    except emprestimos.QuantidadeInvalida:
        flash(
            "A quantidade informada ultrapassa o total "
            "de exemplares pendentes.",
            "error",
        )
        return redirect(url_for("devolucoes.consultar"))

    if resultado["dias_atraso"] > 0:
        dias = resultado["dias_atraso"]

        mensagem = (
            f"Devolução registrada: {resultado['livro_titulo']} "
            f"({resultado['usuario_nome']}). "
            f"Devolvido com {dias} "
            f"{'dia' if dias == 1 else 'dias'} de atraso."
        )

    else:
        mensagem = (
            f"Devolução registrada: {resultado['livro_titulo']} "
            f"({resultado['usuario_nome']}). Devolvido no prazo."
        )

    if quantidade > 1 or resultado["quantidade_pendente"] > 0:
        mensagem += (
            f" Quantidade devolvida: "
            f"{resultado['quantidade_devolvida']}."
        )

        if resultado["quantidade_pendente"] > 0:
            mensagem += (
                f" Restam {resultado['quantidade_pendente']} "
                "exemplares pendentes."
            )
        else:
            mensagem += " Todos os exemplares foram devolvidos."

    flash(mensagem, "success")

    prontas = [
        r for r in reservas_repository.listar_prontas()
        if r["id_livro"] == resultado["id_livro"]
    ]

    if prontas:
        reserva = prontas[0]

        telefone = formatar_telefone(
            reserva["usuario_telefone"]
        )

        flash(
            f"O livro {reserva['livro_titulo']} tinha reserva "
            f"e já está disponível. "
            f"Avise {reserva['usuario_nome']} pelo WhatsApp: "
            f"{telefone}. Os detalhes estão na aba Reservas.",
            "info",
        )

    return redirect(url_for("devolucoes.consultar"))