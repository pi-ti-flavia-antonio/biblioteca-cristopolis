from datetime import date, timedelta

import pytest

from app.database import get_db


def html(resposta):
    return resposta.get_data(as_text=True)


def test_historico_vazio_mostra_mensagem(client):
    resposta = client.get("/emprestimos")

    assert resposta.status_code == 200
    assert "Nenhum empréstimo registrado ainda." in html(resposta)


def test_realizar_emprestimo_valido(client, post, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)

    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})
    assert resposta.status_code == 302

    pagina = html(client.get("/emprestimos"))
    assert "Dom Casmurro" in pagina
    assert "Maria Oliveira" in pagina
    assert ">Ativo<" in pagina


def test_emprestimo_calcula_previsao_de_15_dias(client, post, criar_usuario, criar_livro, consulta):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)

    post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})

    linha = consulta("SELECT data_emprestimo, data_devolucao_prevista FROM emprestimo")[0]
    esperado = date.fromisoformat(linha["data_emprestimo"]) + timedelta(days=15)
    assert linha["data_devolucao_prevista"] == esperado.isoformat()


def test_sem_selecao_mostra_erros(client, post):
    resposta = post("/emprestimos/novo", {"id_usuario": "", "id_livro": ""})

    assert resposta.status_code == 400
    assert "Selecione o usuário." in html(resposta)
    assert "Selecione o livro." in html(resposta)


def test_bloqueia_livro_sem_exemplar_disponivel(client, post, criar_usuario, criar_livro, registrar_emprestimo):
    id_livro = criar_livro("Dom Casmurro", quantidade=1)
    registrar_emprestimo(id_livro)  # ocupa o único exemplar
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")

    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})

    assert resposta.status_code == 400
    assert "não tem exemplares disponíveis" in html(resposta)


def test_bloqueia_o_terceiro_emprestimo_da_mesma_pessoa(client, post, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    registrar_emprestimo(criar_livro("1984", quantidade=1), id_usuario=id_usuario)
    registrar_emprestimo(criar_livro("Duna", quantidade=1), id_usuario=id_usuario)

    novo_livro = criar_livro("Dom Casmurro", quantidade=1)
    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": novo_livro})

    assert resposta.status_code == 400
    assert "já está com 2 livros emprestados" in html(resposta)


def test_permite_ate_dois_livros_quaisquer_inclusive_o_mesmo_titulo(post, criar_usuario, criar_livro, consulta):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=2)

    primeiro = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})
    segundo = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})

    assert primeiro.status_code == 302
    assert segundo.status_code == 302
    assert consulta("SELECT COUNT(*) AS total FROM emprestimo WHERE status = 'ativo'")[0]["total"] == 2


def test_devolver_um_livro_libera_um_novo_emprestimo(post, criar_usuario, criar_livro, registrar_emprestimo, consulta):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    registrar_emprestimo(criar_livro("1984", quantidade=1), id_usuario=id_usuario)
    registrar_emprestimo(criar_livro("Duna", quantidade=1), id_usuario=id_usuario)
    novo_livro = criar_livro("Dom Casmurro", quantidade=1)
    assert post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": novo_livro}).status_code == 400

    id_emprestimo = consulta("SELECT id_emprestimo FROM emprestimo")[0]["id_emprestimo"]
    post(f"/devolucoes/{id_emprestimo}/registrar")

    assert post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": novo_livro}).status_code == 302


def test_usuario_pode_pegar_outro_livro_apos_devolucao(client, post, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    livro_devolvido = criar_livro("1984", quantidade=1)
    registrar_emprestimo(livro_devolvido, status="devolvido", id_usuario=id_usuario)

    novo_livro = criar_livro("Dom Casmurro", quantidade=1)
    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": novo_livro})

    assert resposta.status_code == 302


def test_historico_marca_atraso_de_emprestimo_vencido(app, client, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)
    with app.app_context():
        db = get_db()
        with db:
            db.execute(
                "INSERT INTO emprestimo (data_emprestimo, data_devolucao_prevista, status, id_usuario, id_livro) "
                "VALUES ('2020-01-01', '2020-01-15', 'ativo', ?, ?)",
                (id_usuario, id_livro),
            )

    pagina = html(client.get("/emprestimos"))

    assert ">Atrasado<" in pagina


def test_busca_por_livro_ou_usuario(client, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario_a = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro_a = criar_livro("Dom Casmurro", quantidade=1)
    registrar_emprestimo(id_livro_a, id_usuario=id_usuario_a)

    id_usuario_b = criar_usuario("Carlos Souza", cpf="52998224725")
    id_livro_b = criar_livro("1984", quantidade=1)
    registrar_emprestimo(id_livro_b, id_usuario=id_usuario_b)

    pagina = html(client.get("/emprestimos", query_string={"q": "Casmurro"}))
    assert "Maria Oliveira" in pagina
    assert "Carlos Souza" not in pagina

    pagina = html(client.get("/emprestimos", query_string={"q": "carlos"}))
    assert "Carlos Souza" in pagina
    assert "Dom Casmurro" not in pagina


def test_post_sem_token_csrf_e_recusado(post, consulta, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)

    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro}, com_token=False)

    assert resposta.status_code == 400
    assert consulta("SELECT id_emprestimo FROM emprestimo") == []


def test_painel_mostra_emprestimos_ativos_e_atrasados(app, client, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)
    with app.app_context():
        db = get_db()
        with db:
            db.execute(
                "INSERT INTO emprestimo (data_emprestimo, data_devolucao_prevista, status, id_usuario, id_livro) "
                "VALUES ('2020-01-01', '2020-01-15', 'ativo', ?, ?)",
                (id_usuario, id_livro),
            )

    pagina = html(client.get("/"))

    assert '<span class="stat-card__value">1</span>' in pagina
    assert "1 em atraso" in pagina
    assert "Dom Casmurro" in pagina


def test_painel_mostra_total_mesmo_com_mais_emprestimos_que_a_lista_recente(app, client, criar_usuario, criar_livro):
    with app.app_context():
        db = get_db()
        with db:
            for numero in range(7):
                id_usuario = db.execute(
                    "INSERT INTO usuario (nome, cpf, telefone) VALUES (?, ?, ?)",
                    (f"Usuário {numero}", str(10000000000 + numero), "67999990000"),
                ).lastrowid
                id_livro = db.execute(
                    "INSERT INTO livro (titulo, autor, quantidade_total) VALUES (?, 'Autor', 1)",
                    (f"Livro {numero}",),
                ).lastrowid
                db.execute(
                    "INSERT INTO emprestimo (data_emprestimo, data_devolucao_prevista, status, id_usuario, id_livro) "
                    "VALUES ('2026-09-01', '2026-09-15', 'ativo', ?, ?)",
                    (id_usuario, id_livro),
                )

    pagina = html(client.get("/"))

    assert '<span class="stat-card__value">7</span>' in pagina


def test_menu_destaca_a_secao_atual(client):
    pagina = html(client.get("/emprestimos"))

    assert 'class="sidebar__link is-active" aria-current="page">Empréstimos' in pagina
    assert 'class="sidebar__link">Usuários' in pagina


def test_formulario_tem_link_para_cadastrar_livro_faltante(client, criar_livro):
    criar_livro("Dom Casmurro", quantidade=1)  # mesmo com livros cadastrados, o aviso deve aparecer

    pagina = html(client.get("/emprestimos/novo"))

    assert "não está cadastrado no acervo" in pagina
    assert 'href="/livros/novo?voltar=emprestimo"' in pagina


def test_menu_lateral_abre_direto_em_realizar_emprestimo(client):
    pagina = html(client.get("/"))

    assert 'href="/emprestimos/novo" class="sidebar__link">Empréstimos' in pagina


def test_abas_seguem_a_ordem_realizar_historico_reservas(client):
    pagina = html(client.get("/emprestimos/novo"))

    realizar = pagina.index(">Realizar empréstimo</a>")
    historico = pagina.index(">Histórico de empréstimos</a>")
    reservas = pagina.index(">Reservas</a>")
    assert realizar < historico < reservas



def _json(resposta):
    return resposta.get_json()["itens"]


def test_formulario_tem_dois_campos_de_busca_com_sugestoes(client):
    pagina = html(client.get("/emprestimos/novo"))

    assert pagina.count('role="combobox"') == 2
    assert 'data-url="/usuarios/sugestoes"' in pagina
    assert 'data-url="/livros/sugestoes"' in pagina
    assert 'src="/static/js/busca.js"' in pagina
    assert 'name="id_usuario" value=""' in pagina
    assert 'name="id_livro" value=""' in pagina


def test_formulario_nao_tem_mais_botao_buscar(client):
    pagina = html(client.get("/emprestimos/novo"))

    assert 'name="acao"' not in pagina
    assert ">Buscar<" not in pagina


def test_sugestoes_de_livros_ignoram_acento_e_caixa(client, criar_livro):
    criar_livro("O Pequeno Príncipe", "Antoine de Saint-Exupéry")
    criar_livro("1984", "George Orwell")

    for termo in ["principe", "PRÍNCIPE", "pequeno pri"]:
        itens = _json(client.get("/livros/sugestoes", query_string={"q": termo}))
        assert [i["titulo"] for i in itens] == ["O Pequeno Príncipe"], termo


def test_sugestoes_de_livros_acham_por_autor_e_por_isbn(client, criar_livro):
    criar_livro("Dom Casmurro", "Machado de Assis", isbn="9788535902775")
    criar_livro("1984", "George Orwell")

    por_autor = _json(client.get("/livros/sugestoes", query_string={"q": "machado"}))
    por_isbn = _json(client.get("/livros/sugestoes", query_string={"q": "978-85-359"}))

    assert [i["titulo"] for i in por_autor] == ["Dom Casmurro"]
    assert [i["titulo"] for i in por_isbn] == ["Dom Casmurro"]


def test_sugestoes_de_livros_informam_a_disponibilidade(client, criar_livro, registrar_emprestimo):
    id_esgotado = criar_livro("Quincas Borba", quantidade=1)
    registrar_emprestimo(id_esgotado)
    criar_livro("Quincas Borba Dois", quantidade=3)

    itens = {i["titulo"]: i for i in _json(client.get("/livros/sugestoes", query_string={"q": "quincas"}))}

    assert itens["Quincas Borba"]["disponiveis"] == 0
    assert itens["Quincas Borba Dois"]["disponiveis"] == 3
    assert set(itens["Quincas Borba"]) == {"id", "titulo", "subtitulo", "disponiveis"}


def test_sugestoes_sem_termo_voltam_vazias(client, criar_livro, criar_usuario):
    criar_livro("Dom Casmurro")
    criar_usuario("Maria Oliveira", cpf="12345678909")

    assert _json(client.get("/livros/sugestoes")) == []
    assert _json(client.get("/livros/sugestoes", query_string={"q": "   "})) == []
    assert _json(client.get("/usuarios/sugestoes")) == []


def test_sugestoes_mostram_no_maximo_seis(client, criar_livro):
    for numero in range(10):
        criar_livro(f"Livro {numero}")

    assert len(_json(client.get("/livros/sugestoes", query_string={"q": "livro"}))) == 6


def test_sugestoes_sem_resultado_voltam_vazias(client, criar_livro):
    criar_livro("Dom Casmurro")

    assert _json(client.get("/livros/sugestoes", query_string={"q": "xyz"})) == []


def test_sugestoes_de_usuarios_ignoram_acento_e_caixa(client, criar_usuario):
    criar_usuario("José Antônio", cpf="12345678909")
    criar_usuario("Carlos Souza", cpf="52998224725")

    for termo in ["jose antonio", "JOSÉ ANTÔNIO", "antonio"]:
        itens = _json(client.get("/usuarios/sugestoes", query_string={"q": termo}))
        assert [i["titulo"] for i in itens] == ["José Antônio"], termo


def test_sugestoes_de_usuarios_acham_cpf_com_ou_sem_pontuacao(client, criar_usuario):
    criar_usuario("José Antônio", cpf="12345678909")
    criar_usuario("Carlos Souza", cpf="52998224725")

    for termo in ["529.982.247-25", "52998224725", "529 982 247 25", "52998"]:
        itens = _json(client.get("/usuarios/sugestoes", query_string={"q": termo}))
        assert [i["titulo"] for i in itens] == ["Carlos Souza"], termo


def test_sugestoes_de_usuarios_mostram_so_o_cpf_mascarado(client, criar_usuario):
    criar_usuario("Carlos Souza", cpf="52998224725")

    resposta = client.get("/usuarios/sugestoes", query_string={"q": "carlos"})

    assert _json(resposta)[0]["subtitulo"] == "CPF ***.***.***-25"
    assert "52998224725" not in resposta.get_data(as_text=True)
    assert "529.982" not in resposta.get_data(as_text=True)


def test_formulario_com_usuario_e_livro_escolhidos_mostra_a_faixa(client, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", "Machado de Assis")

    pagina = html(client.get("/emprestimos/novo", query_string={"id_usuario": id_usuario, "id_livro": id_livro}))

    assert f'name="id_usuario" value="{id_usuario}"' in pagina
    assert f'name="id_livro" value="{id_livro}"' in pagina
    assert "Maria Oliveira (***.***.***-09)" in pagina
    assert "12345678909" not in pagina and "123.456.789-09" not in pagina
    assert "Dom Casmurro, de Machado de Assis" in pagina


def test_erro_de_validacao_mantem_o_que_ja_foi_escolhido(post, criar_usuario):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")

    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": ""})
    pagina = html(resposta)

    assert resposta.status_code == 400
    assert "Selecione o livro." in pagina
    assert f'name="id_usuario" value="{id_usuario}"' in pagina
    assert "Maria Oliveira" in pagina


def test_formulario_tem_link_para_cadastrar_usuario_faltante(client):
    pagina = html(client.get("/emprestimos/novo"))

    assert "O usuário que você procura não está cadastrado?" in pagina
    assert 'href="/usuarios/novo?voltar=emprestimo"' in pagina


def test_arquivo_de_busca_e_servido(client):
    resposta = client.get("/static/js/busca.js")

    assert resposta.status_code == 200
    assert b"role=option" in resposta.data


def test_sugestoes_do_historico_trazem_livros_e_usuarios_com_emprestimo(client, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro")
    criar_livro("Dom Quixote")  # nunca emprestado, nao deve aparecer
    registrar_emprestimo(id_livro, id_usuario=id_usuario)

    por_livro = _json(client.get("/emprestimos/sugestoes", query_string={"q": "dom"}))
    por_usuario = _json(client.get("/emprestimos/sugestoes", query_string={"q": "MARIA"}))

    assert [(i["rotulo"], i["titulo"]) for i in por_livro] == [("Livro", "Dom Casmurro")]
    assert [(i["rotulo"], i["titulo"]) for i in por_usuario] == [("Usuário", "Maria Oliveira")]


def test_sugestoes_do_historico_ignoram_acento(client, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario = criar_usuario("José Antônio", cpf="12345678909")
    registrar_emprestimo(criar_livro("Vidas Secas"), id_usuario=id_usuario)

    itens = _json(client.get("/emprestimos/sugestoes", query_string={"q": "jose antonio"}))

    assert [i["titulo"] for i in itens] == ["José Antônio"]


def test_sugestoes_das_devolucoes_so_olham_emprestimos_ativos(client, criar_usuario, criar_livro, registrar_emprestimo):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    registrar_emprestimo(criar_livro("Dom Casmurro"), id_usuario=id_usuario, status="devolvido")
    registrar_emprestimo(criar_livro("Dom Quixote"), id_usuario=id_usuario)

    historico = _json(client.get("/emprestimos/sugestoes", query_string={"q": "dom"}))
    ativos = _json(client.get("/emprestimos/sugestoes", query_string={"q": "dom", "ativos": "1"}))

    assert {i["titulo"] for i in historico} == {"Dom Casmurro", "Dom Quixote"}
    assert [i["titulo"] for i in ativos] == ["Dom Quixote"]


def test_sugestoes_do_historico_sem_termo_voltam_vazias(client):
    assert _json(client.get("/emprestimos/sugestoes")) == []


def test_as_quatro_barras_de_consulta_tem_sugestoes(client):
    esperado = {
        "/livros": 'data-url="/livros/sugestoes"',
        "/usuarios": 'data-url="/usuarios/sugestoes?inativos=1"',
        "/emprestimos": 'data-url="/emprestimos/sugestoes"',
        "/devolucoes": 'data-url="/emprestimos/sugestoes?ativos=1"',
    }
    for rota, trecho in esperado.items():
        pagina = html(client.get(rota))
        assert "data-busca-filtro" in pagina, rota
        assert trecho in pagina, rota
        assert 'role="combobox"' in pagina, rota
        assert 'name="q"' in pagina, rota


def test_barra_de_consulta_mantem_o_termo_e_o_botao_buscar(client, criar_livro):
    criar_livro("Dom Casmurro")

    pagina = html(client.get("/livros", query_string={"q": "casmurro"}))

    assert 'value="casmurro"' in pagina
    assert ">Buscar<" in pagina
    assert ">Limpar<" in pagina


def test_script_de_busca_e_carregado_em_todas_as_paginas(client):
    for rota in ["/", "/livros", "/usuarios", "/emprestimos", "/devolucoes", "/emprestimos/novo", "/emprestimos/reservas"]:
        assert 'src="/static/js/busca.js"' in html(client.get(rota)), rota


def test_tela_e_mensagem_mostram_o_prazo_de_15_dias(client, post, criar_usuario, criar_livro):
    id_usuario = criar_usuario("Maria Oliveira", cpf="12345678909")
    id_livro = criar_livro("Dom Casmurro", quantidade=1)

    post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro})
    pagina = html(client.get("/emprestimos/novo"))

    assert f"Devolução prevista para {(date.today() + timedelta(days=15)).strftime('%d/%m/%Y')}." in pagina
    assert "15 dias" in pagina


def test_emprestimos_ativos_com_prazo_antigo_de_30_dias_passam_para_15(tmp_path):
    import sqlite3

    from app import create_app

    caminho = tmp_path / "antigo.db"
    create_app({"TESTING": True, "DATABASE": caminho, "SECRET_KEY": "teste"})
    hoje = date.today()
    dia = hoje - timedelta(days=5)
    with sqlite3.connect(caminho) as banco:
        banco.execute("INSERT INTO usuario (nome) VALUES ('Leitor')")
        banco.execute("INSERT INTO livro (titulo, autor, quantidade_total) VALUES ('Livro', 'Autor', 5)")
        linhas = [
            # ativo com o prazo antigo, devolvido com o prazo antigo, ativo com prazo combinado de outro tamanho
            (dia.isoformat(), (dia + timedelta(days=30)).isoformat(), "ativo"),
            (dia.isoformat(), (dia + timedelta(days=30)).isoformat(), "devolvido"),
            (dia.isoformat(), (dia + timedelta(days=7)).isoformat(), "ativo"),
        ]
        banco.executemany(
            "INSERT INTO emprestimo (data_emprestimo, data_devolucao_prevista, status, id_usuario, id_livro) VALUES (?, ?, ?, 1, 1)",
            linhas,
        )
        banco.execute("PRAGMA user_version = 0")  # como um banco de antes da mudança do prazo
    banco.close()

    for _ in range(2):  # abrir de novo não pode mudar nada além da primeira vez
        create_app({"TESTING": True, "DATABASE": caminho, "SECRET_KEY": "teste"})
        with sqlite3.connect(caminho) as banco:
            previstas = [linha[0] for linha in banco.execute("SELECT data_devolucao_prevista FROM emprestimo ORDER BY id_emprestimo")]
        banco.close()
        assert previstas == [
            (dia + timedelta(days=15)).isoformat(),
            (dia + timedelta(days=30)).isoformat(),
            (dia + timedelta(days=7)).isoformat(),
        ]


# Professor e instituição: sem limite de empréstimos e com 30 dias de prazo

TIPO_SEM_LIMITE = "instituição"


def test_tipo_sem_limite_pode_pegar_mais_de_dois_livros(post, criar_usuario, criar_livro, consulta):
    id_usuario = criar_usuario("Escola Municipal", cpf=None, tipo_usuario=TIPO_SEM_LIMITE)
    livros = [criar_livro(f"Livro {n}", quantidade=1) for n in range(5)]

    respostas = [post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro}) for id_livro in livros]

    assert [r.status_code for r in respostas] == [302] * 5
    assert consulta("SELECT COUNT(*) AS total FROM emprestimo WHERE status = 'ativo'")[0]["total"] == 5


def test_os_outros_tipos_continuam_com_limite_de_dois(post, criar_usuario, criar_livro):
    for tipo in ("aluno", "comunidade", "responsável", None):
        id_usuario = criar_usuario(f"Pessoa {tipo}", cpf=None, tipo_usuario=tipo)
        livros = [criar_livro(f"{tipo} livro {n}", quantidade=1) for n in range(3)]

        respostas = [post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro}) for id_livro in livros]

        assert [r.status_code for r in respostas] == [302, 302, 400], tipo


def test_tipo_sem_limite_continua_sujeito_as_outras_regras(post, criar_usuario, criar_livro, consulta):
    id_usuario = criar_usuario("Escola Ativa", cpf=None, tipo_usuario=TIPO_SEM_LIMITE)
    livro = criar_livro("Único Exemplar", quantidade=1)

    assert post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": livro}).status_code == 302
    sem_exemplar = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": livro})

    assert sem_exemplar.status_code == 400
    assert "não tem exemplares disponíveis" in html(sem_exemplar)
    assert consulta("SELECT COUNT(*) AS total FROM emprestimo")[0]["total"] == 1


def test_quem_ja_tem_varios_emprestimos_ainda_pode_pegar_outro(post, criar_usuario, criar_livro, registrar_emprestimo, consulta):
    id_usuario = criar_usuario("Escola Leitora", cpf=None, tipo_usuario=TIPO_SEM_LIMITE)
    for n in range(3):
        registrar_emprestimo(criar_livro(f"Em casa {n}", quantidade=1), id_usuario=id_usuario)

    resposta = post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": criar_livro("Quarto livro", quantidade=1)})

    assert resposta.status_code == 302
    assert consulta("SELECT COUNT(*) AS total FROM emprestimo WHERE status = 'ativo'")[0]["total"] == 4


@pytest.mark.parametrize("tipo", ["professor", "instituição"])
def test_professor_e_instituicao_sem_limite_e_com_30_dias(post, criar_usuario, criar_livro, consulta, tipo):
    id_usuario = criar_usuario("Quem Ensina", cpf=None, tipo_usuario=tipo)
    livros = [criar_livro(f"Livro {n}", quantidade=1) for n in range(4)]

    respostas = [post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": id_livro}) for id_livro in livros]

    assert [r.status_code for r in respostas] == [302] * 4
    previstas = {linha["data_devolucao_prevista"] for linha in consulta("SELECT data_devolucao_prevista FROM emprestimo")}
    assert previstas == {(date.today() + timedelta(days=30)).isoformat()}


@pytest.mark.parametrize("tipo", ["aluno", "comunidade", "responsável", None])
def test_os_outros_continuam_com_15_dias(post, criar_usuario, criar_livro, consulta, tipo):
    id_usuario = criar_usuario("Leitor", cpf=None, tipo_usuario=tipo)

    post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": criar_livro("Um", quantidade=1)})

    previstas = consulta("SELECT data_devolucao_prevista FROM emprestimo")
    assert previstas[0]["data_devolucao_prevista"] == (date.today() + timedelta(days=15)).isoformat()


def test_tela_do_emprestimo_explica_os_dois_prazos(client):
    pagina = html(client.get("/emprestimos/novo"))

    assert "15 dias" in pagina and "Para professores e instituições, é de 30 dias." in pagina


@pytest.mark.parametrize("tipo", ["professor", "instituição"])
def test_reabrir_o_sistema_nao_encurta_o_prazo_de_30_dias(app, post, criar_usuario, criar_livro, consulta, tipo):
    from app.database import get_db, init_db

    id_usuario = criar_usuario("Quem Ensina", cpf=None, tipo_usuario=tipo)
    post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": criar_livro("Um", quantidade=1)})

    with app.app_context():
        get_db().execute("PRAGMA user_version = 0")  # como um banco restaurado de uma cópia anterior
        init_db()
        init_db()

    previstas = consulta("SELECT data_devolucao_prevista FROM emprestimo")
    assert previstas[0]["data_devolucao_prevista"] == (date.today() + timedelta(days=30)).isoformat()


def test_a_troca_do_prazo_antigo_roda_uma_vez_so(app, post, criar_usuario, criar_livro, consulta):
    from app.database import get_db, init_db

    id_usuario = criar_usuario("Leitor", cpf=None, tipo_usuario="professor")
    post("/emprestimos/novo", {"id_usuario": id_usuario, "id_livro": criar_livro("Um", quantidade=1)})
    with app.app_context():
        db = get_db()
        with db:
            db.execute("UPDATE usuario SET tipo_usuario = 'aluno'")  # deixou de ser professor depois do empréstimo
        init_db()

    previstas = consulta("SELECT data_devolucao_prevista FROM emprestimo")
    assert previstas[0]["data_devolucao_prevista"] == (date.today() + timedelta(days=30)).isoformat()
