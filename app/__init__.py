import os
import secrets
from datetime import timedelta

from flask import Flask, render_template

from . import auth, database, security
from .versao import VERSAO
from .texto import formatar_cpf, formatar_data, formatar_telefone, mascarar_cnpj, mascarar_cpf
from caminhos import caminho_banco, caminho_chave, caminho_email

MENSAGENS_ERRO = {
    400: "Não foi possível concluir a ação. Volte à página anterior e tente de novo.",
    404: "Página não encontrada.",
    413: "O arquivo enviado é grande demais. Volte e escolha uma foto menor.",
}


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("BIBLIOTECA_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=caminho_banco(),
        ARQUIVO_EMAIL=caminho_email(),
        ARQUIVO_CHAVE=caminho_chave(),
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        MAX_CONTENT_LENGTH=3 * 1024 * 1024,
    )
    if config:
        app.config.update(config)

    database.init_app(app)
    # O login vem antes do CSRF: uma sessão que expirou leva à tela de entrada, não a um erro 400.
    auth.init_app(app)
    security.init_app(app)
    app.jinja_env.filters["cpf"] = formatar_cpf
    app.jinja_env.filters["telefone"] = formatar_telefone
    app.jinja_env.filters["data_br"] = formatar_data
    app.jinja_env.filters["cpf_mascarado"] = mascarar_cpf
    app.jinja_env.filters["cnpj_mascarado"] = mascarar_cnpj

    from .emprestimos import reservas_repository
    from .devolucoes import devolucoes_bp
    from .emprestimos import emprestimos_bp
    from .livros import livros_bp
    from .relatorios import relatorios_bp
    from .routes import main_bp
    from .usuarios import usuarios_bp

    app.context_processor(lambda: {"reservas_novas": reservas_repository.contar_novas, "versao": VERSAO})
    app.register_blueprint(main_bp)
    app.register_blueprint(livros_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(emprestimos_bp)
    app.register_blueprint(devolucoes_bp)
    app.register_blueprint(relatorios_bp)
    app.register_error_handler(400, _pagina_erro)
    app.register_error_handler(404, _pagina_erro)
    app.register_error_handler(413, _pagina_erro)

    return app


def _pagina_erro(erro):
    mensagem = MENSAGENS_ERRO[erro.code]
    return render_template("erro.html", codigo=erro.code, mensagem=mensagem), erro.code
