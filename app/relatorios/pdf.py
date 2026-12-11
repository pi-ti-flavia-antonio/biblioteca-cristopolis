
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..texto import formatar_data

COR_PRIMARIA = colors.HexColor("#1d4e89")
COR_LINHA_PAR = colors.HexColor("#f5f7fa")
COR_BORDA = colors.HexColor("#e3e7ed")


def _status_do_emprestimo(emprestimo):
    if emprestimo["status"] == "devolvido":
        return "Devolvido"

    if emprestimo["atrasado"]:
        if emprestimo["quantidade_devolvida"] > 0:
            return "Atrasado (parcial)"
        return "Atrasado"

    if emprestimo["quantidade_devolvida"] > 0:
        return "Parcialmente devolvido"

    return "Ativo"


def _estilo_da_tabela():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COR_PRIMARIA),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, COR_BORDA),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COR_LINHA_PAR]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ])


def gerar_pdf_periodo(data_inicio, data_fim, total, emprestimos, por_categoria=()):
    """Gera o PDF do relatório de empréstimos por período e retorna um BytesIO."""

    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="Relatório de Empréstimos",
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    estilos = getSampleStyleSheet()

    emprestimos = list(emprestimos)

    total_emprestados = sum(
        e["quantidade"] for e in emprestimos
    )

    total_devolvidos = sum(
        e["quantidade_devolvida"] for e in emprestimos
    )

    total_pendentes = sum(
        e["quantidade_pendente"] for e in emprestimos
    )

    total_atrasados = sum(
        e["quantidade_pendente"]
        for e in emprestimos
        if e["status"] == "ativo" and e["atrasado"]
    )

    elementos = [
        Paragraph(
            "Biblioteca Municipal de Cristópolis",
            estilos["Title"],
        ),
        Paragraph(
            "Relatório de Empréstimos por Período",
            estilos["Heading2"],
        ),
        Spacer(1, 10),
        Paragraph(
            f"Período: {formatar_data(data_inicio.isoformat())} a {formatar_data(data_fim.isoformat())}",
            estilos["Normal"],
        ),
        Paragraph(
            f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            estilos["Normal"],
        ),
        Paragraph(
            f"Total de empréstimos: {total}",
            estilos["Normal"],
        ),
        Spacer(1, 12),
        Paragraph(
            "Resumo dos exemplares",
            estilos["Heading3"],
        ),
    ]

    quadro_resumo = [
        ["Indicador", "Quantidade"],
        ["Exemplares emprestados", str(total_emprestados)],
        ["Exemplares devolvidos", str(total_devolvidos)],
        ["Exemplares pendentes", str(total_pendentes)],
        ["Exemplares atrasados", str(total_atrasados)],
    ]

    tabela_resumo = Table(
        quadro_resumo,
        repeatRows=1,
        colWidths=[11 * cm, 4 * cm],
        hAlign="LEFT",
    )

    tabela_resumo.setStyle(_estilo_da_tabela())

    tabela_resumo.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("FONTNAME", (1, 1), (1, -1), "Helvetica-Bold"),
    ]))

    elementos.extend([
        tabela_resumo,
        Spacer(1, 8),
        Paragraph(
            "Situação atual dos exemplares emprestados no período selecionado.",
            estilos["Normal"],
        ),
        Spacer(1, 16),
    ])

    if por_categoria:
        elementos.append(
            Paragraph(
                "Empréstimos por categoria",
                estilos["Heading3"],
            )
        )

        quadro = [["Categoria", "Exemplares"]]

        quadro += [
            [
                Paragraph(
                    escape(str(linha["categoria"])),
                    estilos["BodyText"],
                ),
                str(linha["total"]),
            ]
            for linha in por_categoria
        ]

        tabela_categorias = Table(
            quadro,
            repeatRows=1,
            colWidths=[11 * cm, 4 * cm],
            hAlign="LEFT",
        )

        tabela_categorias.setStyle(_estilo_da_tabela())

        tabela_categorias.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ]))

        elementos.extend([
            tabela_categorias,
            Spacer(1, 16),
        ])

    elementos.append(
        Paragraph("Lista de empréstimos", estilos["Heading3"])
    )

    linhas = [[
        "Livro",
        "Usuário",
        "Empréstimo",
        "Emp.",
        "Dev.",
        "Pend.",
        "Status",
    ]]

    for emprestimo in emprestimos:
        linhas.append([
            Paragraph(
                escape(str(emprestimo["livro_titulo"])),
                estilos["BodyText"],
            ),
            Paragraph(
                escape(str(emprestimo["usuario_nome"])),
                estilos["BodyText"],
            ),
            formatar_data(emprestimo["data_emprestimo"]),
            str(emprestimo["quantidade"]),
            str(emprestimo["quantidade_devolvida"]),
            str(emprestimo["quantidade_pendente"]),
            Paragraph(
                _status_do_emprestimo(emprestimo),
                estilos["BodyText"],
            ),
        ])

    if not emprestimos:
        elementos.append(
            Paragraph(
                "Nenhum empréstimo registrado nesse período.",
                estilos["Normal"],
            )
        )

    else:
        tabela = Table(
            linhas,
            repeatRows=1,
            colWidths=[
                3.8 * cm,
                3.4 * cm,
                2.4 * cm,
                1.2 * cm,
                1.2 * cm,
                1.2 * cm,
                3.2 * cm,
            ],
            hAlign="LEFT",
        )

        tabela.setStyle(_estilo_da_tabela())

        tabela.setStyle(TableStyle([
            ("ALIGN", (2, 1), (5, -1), "CENTER"),
            ("ALIGN", (3, 0), (5, 0), "CENTER"),
        ]))

        elementos.extend([
            tabela,
            Spacer(1, 8),
            Paragraph(
                "Legenda: Emp. = Emprestados | Dev. = Devolvidos | Pend. = Pendentes",
                estilos["Normal"],
            ),
        ])

    documento.build(elementos)

    buffer.seek(0)

    return buffer
