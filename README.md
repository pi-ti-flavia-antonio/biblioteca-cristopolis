
# Biblioteca Municipal de Cristópolis

![Versão](https://img.shields.io/badge/versão-1.2.0-blue)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Flask](https://img.shields.io/badge/Backend-Flask-green)
![SQLite](https://img.shields.io/badge/Banco-SQLite-blue)
![Testes](https://img.shields.io/badge/Testes-700%20aprovados-brightgreen)

Sistema de gestão de acervo e empréstimos da Biblioteca Municipal de Cristópolis (BA), desenvolvido no Projeto Integrador de Tecnologia da Informação II (UFMS Digital).

O sistema funciona como um aplicativo desktop para Windows, com armazenamento local e funcionamento offline. A conexão com a internet é utilizada para consultas por ISBN, recuperação de senha por e-mail e envio de backups ao Google Drive.

**Versão atual: 1.2.0 — dezembro de 2026.**

## O que o sistema faz

### Livros

- Cadastro, edição, exclusão e consulta de livros.
- Busca por título, autor ou ISBN, sem diferenciar acentos e letras maiúsculas.
- Sugestões automáticas durante a digitação.
- Preenchimento automático de título, autor e ano pela Open Library, com o Google Books como segunda tentativa.
- Cadastro manual quando não houver conexão com a internet.
- Controle da quantidade total e disponível de exemplares.
- Atualização automática da disponibilidade após empréstimos e devoluções.

### Usuários

- Cadastro, edição e consulta de usuários.
- Busca por nome, CPF, CNPJ, representante da instituição ou número da carteirinha.
- Cadastro de professores, alunos, responsáveis, membros da comunidade e instituições.
- Cadastro de instituições com CNPJ opcional e identificação de um representante autorizado a realizar empréstimos.
- Validação dos dígitos verificadores do CPF e do CNPJ.
- Suporte ao formato alfanumérico do CNPJ.
- Exibição mascarada do CPF e do CNPJ nas consultas.
- Validação do formato de telefone e e-mail, sem confirmar a existência desses contatos.
- Cadastro de fotos em JPEG ou PNG, armazenadas no próprio banco de dados e incluídas no backup.
- Número de carteirinha único por usuário.
- Números de 1 a 11046 reservados para carteirinhas antigas.
- Geração automática de novas carteirinhas a partir de 11047.

### Exclusão, inativação e reativação de usuários

- Usuários com empréstimos pendentes ou reservas ativas não podem ser excluídos nem inativados.
- Usuários sem histórico de empréstimos ou reservas podem ser excluídos.
- Usuários com histórico podem ser inativados, preservando os registros anteriores.
- Usuários inativos não aparecem nas buscas de empréstimos e reservas.
- Possibilidade de consultar e reativar usuários inativos.
- Ao tentar cadastrar o CPF de um usuário inativo, o sistema oferece a opção de reativação.

### Empréstimos

- Seleção de usuários e livros por campos de busca com sugestões automáticas.
- Registro de múltiplos exemplares de um mesmo título em uma única operação.
- Seleção da quantidade de exemplares no momento do empréstimo.
- Validação automática da disponibilidade em estoque.
- Controle do limite de empréstimos considerando a quantidade de exemplares pendentes.
- Cálculo automático do prazo de devolução.
- Consulta das quantidades emprestadas, devolvidas e pendentes.
- Identificação de empréstimos ativos, parcialmente devolvidos, devolvidos e atrasados.
- Atalhos para cadastrar usuários ou livros durante o processo de empréstimo.

#### Regras de empréstimo

| Tipo de usuário | Limite de exemplares pendentes | Prazo de devolução |
|---|---|---|
| Aluno | 2 | 15 dias |
| Responsável | 2 | 15 dias |
| Comunidade | 2 | 15 dias |
| Professor | Sem limite por usuário | 30 dias |
| Instituição | Sem limite por usuário | 30 dias |
| Demais usuários | 2 | 15 dias |

Todos os empréstimos estão sujeitos à disponibilidade de exemplares no acervo.

### Devoluções

- Registro de devoluções individuais, parciais ou definitivas.
- Seleção da quantidade de exemplares devolvidos.
- Validação da quantidade informada em relação aos exemplares pendentes.
- Atualização automática do estoque.
- Liberação do limite de empréstimos conforme os exemplares são devolvidos.
- Identificação de devoluções realizadas com atraso.
- Histórico das operações de devolução armazenado no banco de dados.
- Encerramento automático do empréstimo quando todos os exemplares forem devolvidos.
- Janela de confirmação com a quantidade devolvida e a quantidade que permanecerá pendente.

#### Exemplo de devolução parcial

Uma instituição realiza o empréstimo de 15 exemplares de um mesmo título.

| Operação | Emprestados | Devolvidos | Pendentes | Status |
|---|---:|---:|---:|---|
| Empréstimo inicial | 15 | 0 | 15 | Ativo |
| Devolução de 5 exemplares | 15 | 5 | 10 | Parcialmente devolvido |
| Devolução de 10 exemplares | 15 | 15 | 0 | Devolvido |

Cada devolução atualiza imediatamente a disponibilidade dos exemplares no estoque.

### Reservas

- Reserva de livros sem exemplares disponíveis.
- Fila de reservas por ordem de chegada.
- Uma unidade por reserva.
- Sinalização das reservas disponíveis conforme a quantidade de exemplares em estoque.
- Integração com devoluções parciais, permitindo sinalizar mais de uma reserva quando houver exemplares disponíveis.
- Conversão da reserva em empréstimo no momento da retirada.
- Validação do limite de empréstimos do usuário.
- Cancelamento de reservas.
- Contador de novas reservas disponíveis no menu.
- Aviso de disponibilidade com telefone do usuário.
- Botão para abrir o WhatsApp com mensagem pronta.

### Relatórios

- Consulta de empréstimos por período de até um ano.
- Quantidade de exemplares emprestados, devolvidos, pendentes e atrasados.
- Relatório de exemplares em atraso.
- Totalização de exemplares por categoria.
- Identificação de empréstimos parcialmente devolvidos.
- Exportação de relatórios em PDF.
- Relatórios com colunas de quantidades emprestadas, devolvidas e pendentes.

Os totais do relatório por período representam a situação atual dos exemplares emprestados dentro do intervalo selecionado.

### Painel inicial

- Total de livros cadastrados.
- Total de exemplares atualmente emprestados.
- Quantidade de empréstimos ativos.
- Total de usuários.
- Aviso de exemplares em atraso.
- Lista de empréstimos recentes.
- Identificação das quantidades pendentes e dos empréstimos parcialmente devolvidos.

### Confirmação de operações

As principais operações apresentam uma janela de confirmação antes de gravar alterações:

- Cadastro e edição de registros.
- Registro de empréstimos.
- Registro de reservas.
- Retirada de exemplares reservados.
- Devoluções parciais e definitivas.
- Cancelamento de reservas.

Somente a confirmação positiva grava a operação. O botão Não ou a tecla Esc permite cancelar.

A exclusão de livros e usuários possui uma página própria de confirmação.

### Login e segurança

- Conta de acesso destinada à funcionária responsável pela biblioteca.
- Cadastro inicial de nome, usuário e senha.
- Senha com no mínimo oito caracteres.
- Armazenamento de senhas utilizando hash.
- Proteção das páginas por autenticação.
- Proteção dos formulários contra requisições forjadas (CSRF).
- Expiração da sessão após 30 minutos de inatividade.
- Bloqueio temporário de 60 segundos após cinco tentativas incorretas de login.
- Alteração de nome, usuário e senha pela opção Minha conta.
- Recuperação de senha por e-mail.
- Código de recuperação de seis dígitos, válido por dez minutos, com limite de cinco tentativas.

O envio de e-mails utiliza uma conta Gmail com senha de aplicativo, configurada por meio de:

```bash
python configurar_email.py
```

As configurações ficam armazenadas no arquivo `email.json`, na pasta de dados, fora do Git.

Quando necessário, a redefinição manual da senha pode ser realizada no computador da biblioteca:

```bash
python redefinir_senha.py
```

O login protege o acesso à interface do sistema, mas não criptografa o banco de dados local. Por isso, o computador da biblioteca também deve possuir proteção de acesso pelo Windows.

## Tecnologias

| Tecnologia | Finalidade |
|---|---|
| Python 3.12 | Linguagem de programação |
| Flask | Backend e regras de negócio |
| SQLite | Banco de dados local |
| HTML e CSS | Interface do sistema |
| Jinja | Templates HTML |
| JavaScript | Buscas, confirmações e interações da interface |
| pywebview | Janela desktop |
| Requests | Consultas às APIs de livros |
| ReportLab | Geração de relatórios em PDF |
| Cryptography | Criptografia dos backups |
| Google Drive API | Armazenamento de backups na nuvem |
| PyInstaller | Geração dos executáveis Windows |
| Pytest | Testes automatizados |

## Principais decisões de desenvolvimento

- **Arquitetura local:** Flask, SQLite e pywebview permitem executar o sistema sem instalar um servidor externo.
- **Funcionamento offline:** as operações principais não dependem de internet.
- **Interface desktop:** o sistema foi desenvolvido para computadores e notebooks, com janela mínima de 900 x 600.
- **Regras de negócio centralizadas:** disponibilidade, limites de empréstimos, prazos e devoluções são validados no backend.
- **Empréstimos por quantidade:** múltiplos exemplares de um mesmo título são registrados em uma única operação.
- **Histórico de devoluções:** cada devolução parcial ou definitiva é registrada separadamente.
- **Integridade dos dados:** operações de empréstimos e devoluções utilizam transações no banco de dados.
- **Migração automática:** bancos de versões anteriores são atualizados sem exigir a recriação dos cadastros.
- **Consulta por ISBN:** integração opcional com APIs REST da Open Library e Google Books.
- **Buscas dinâmicas:** sugestões fornecidas pelo servidor, com proteção dos dados pessoais.
- **Reservas:** sinalização por ordem de chegada, considerando os exemplares disponíveis.
- **Servidor local:** o Flask aceita conexões apenas do próprio computador (`127.0.0.1`), sem modo de depuração.
- **Acessibilidade:** HTML semântico, campos com rótulos, avisos acessíveis e identificação do item atual do menu.

## Como instalar e usar

Desenvolvido e testado com Python 3.12.

### Clonar o repositório

```bash
git clone https://github.com/pi-ti-flavia-antonio/biblioteca-cristopolis.git
cd biblioteca-cristopolis
```

### Criar o ambiente virtual

```bash
python -m venv venv
```

No Git Bash:

```bash
source venv/Scripts/activate
```

No Prompt de Comando do Windows:

```cmd
venv\Scripts\activate
```

### Instalar as dependências

```bash
pip install -r requirements.txt
```

### Executar o sistema

```bash
python main.py
```

O sistema será aberto em uma janela desktop.

O banco de dados é criado automaticamente na primeira execução.

## Executável para Windows

O repositório possui arquivos de configuração do PyInstaller para gerar os executáveis do sistema e do backup.

```bash
pip install pyinstaller
```

### Gerar o executável do sistema

```bash
python -m PyInstaller --noconfirm --clean BibliotecaCristopolis.spec
```

### Gerar o executável do backup

```bash
python -m PyInstaller --noconfirm --clean BackupBiblioteca.spec
```

Os arquivos gerados ficam na pasta `dist/`, que não é enviada ao GitHub.

Quando executado pelo Python, o banco fica em:

```text
data/biblioteca.db
```

Quando executado como aplicativo Windows, os dados ficam em:

```text
%LOCALAPPDATA%\BibliotecaCristopolis\data
```

Ao migrar uma instalação que utiliza Python para o executável, é necessário preservar o banco de dados e os demais arquivos de configuração e backup.

Consulte a documentação técnica antes de realizar a migração.

## Atualização de instalações existentes

A versão 1.2.0 possui migrações automáticas para bancos de versões anteriores.

As migrações incluem:

- Adição da quantidade de exemplares emprestados.
- Adição da quantidade de exemplares devolvidos.
- Criação da tabela de histórico de devoluções.
- Conversão dos empréstimos antigos para registros de um exemplar.
- Preservação dos identificadores e registros existentes.
- Recuperação do histórico de devoluções antigas quando a data original estiver disponível.
- Preservação das devoluções parciais ao reabrir o sistema.

A versão interna da estrutura do banco é controlada pelo `PRAGMA user_version`.

### Cuidados antes da atualização

1. Fechar o sistema.
2. Realizar uma cópia de segurança dos dados.
3. Preservar a chave de criptografia e as configurações de backup.
4. Validar a migração utilizando uma cópia do banco existente.
5. Substituir os arquivos do aplicativo pela nova versão.
6. Abrir o sistema para executar a migração automática.
7. Conferir os cadastros, empréstimos, devoluções e estoque.
8. Verificar o funcionamento da rotina de backup.

Nunca substituir o banco de produção pelo banco utilizado durante o desenvolvimento.

## Testes automatizados

A versão 1.2.0 possui 700 testes automatizados aprovados.

| Grupo de testes | Quantidade |
|---|---:|
| Testes existentes | 645 |
| Empréstimos múltiplos e devoluções parciais | 29 |
| Migração do banco de dados | 15 |
| Integração com reservas | 6 |
| Recuperação do histórico de devoluções | 5 |
| **Total** | **700** |

### Executar os testes

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Os testes abrangem:

- Autenticação e segurança.
- Cadastro e consulta de livros.
- Cadastro e gerenciamento de usuários.
- Validação de documentos.
- Empréstimos individuais e múltiplos.
- Limites de empréstimos.
- Controle de estoque.
- Devoluções parciais e definitivas.
- Histórico de devoluções.
- Reservas e retiradas.
- Relatórios.
- Migração de bancos antigos.
- Integridade do banco de dados.
- Backup e recuperação.

Os testes utilizam bancos temporários e não modificam os dados existentes na pasta `data/`.

## Organização do código

```text
biblioteca-cristopolis/
├── app/
│   ├── devolucoes/
│   ├── emprestimos/
│   ├── livros/
│   ├── relatorios/
│   ├── usuarios/
│   ├── static/
│   ├── templates/
│   ├── __init__.py
│   ├── database.py
│   ├── routes.py
│   ├── schema.sql
│   ├── security.py
│   ├── texto.py
│   └── versao.py
├── assets/
├── docs/
├── scripts/
├── tests/
├── main.py
├── caminhos.py
├── backup.py
├── backup_main.py
├── criptografia.py
├── drive_backup.py
├── controle_backups.py
├── restaurar_drive.py
├── BibliotecaCristopolis.spec
├── BackupBiblioteca.spec
├── requirements.txt
├── requirements-dev.txt
├── CHANGELOG.md
└── README.md
```

### Principais componentes

- `main.py`: inicializa o Flask e abre a janela desktop.
- `caminhos.py`: define os caminhos dos dados conforme o modo de execução.
- `app/__init__.py`: configura a aplicação e registra os módulos.
- `app/database.py`: conexão, inicialização e migração do banco.
- `app/schema.sql`: estrutura das tabelas e índices.
- `app/security.py`: proteção dos formulários.
- `app/texto.py`: funções auxiliares de validação e formatação.
- `app/versao.py`: versão atual do sistema.
- `routes.py`: tratamento das requisições.
- `repository.py`: acesso ao banco de dados.
- `validacao.py`: validação dos dados.
- `app/templates/`: páginas HTML.
- `app/static/`: arquivos CSS e JavaScript.
- `tests/`: testes automatizados.
- `docs/`: documentação técnica, diagramas e manual do usuário.

## Backup e recuperação

O sistema possui uma rotina de backup automático do banco de dados SQLite, utilizando criptografia Fernet e armazenamento no Google Drive.

A implementação inclui:

- Criação e verificação de backups.
- Verificação da integridade do banco.
- Criptografia dos arquivos.
- Integração com a Google Drive API.
- Reenvio após falhas de conexão.
- Retenção de até sete backups locais já enviados.
- Execução automática pelo Agendador de Tarefas do Windows.
- Execução pelo Python ou pelo `BackupBiblioteca.exe`.
- Procedimentos de recuperação e testes de restauração.

A pasta de destino no Google Drive é definida pela variável de ambiente:

```text
BIBLIOTECA_DRIVE_FOLDER_ID
```

Sem essa configuração, o envio é recusado, o backup criptografado permanece pendente no computador e a execução termina com falha.

As credenciais do Google, os tokens de acesso, as chaves de criptografia e os bancos de dados não são enviados ao GitHub.

Para informações sobre configuração, instalação e restauração, consulte a documentação técnica.

## Documentação

- [Histórico de versões](CHANGELOG.md)
- [Backup e restauração](docs/BACKUP_E_RESTAURACAO.md)
- [Manual do usuário](docs/manual/Manual_do_Usuario.pdf)
- [Configuração de e-mail para recuperação de senha](docs/tutorial_email_recuperacao.pdf)
- [Diagrama Entidade-Relacionamento](docs/banco/diagrama_er.png)
- [Diagramas do sistema](docs/diagramas/)

## Desenvolvimento

Projeto desenvolvido para a Biblioteca Municipal de Cristópolis (BA), no curso de Tecnologia da Informação da Universidade Federal de Mato Grosso do Sul (UFMS Digital).

### Desenvolvedores

- Antonio do Nascimento de Souza
- Flávia Fogaça

## Situação do projeto

Sistema em uso na Biblioteca Municipal de Cristópolis desde novembro de 2026.

A versão 1.2.0 adiciona suporte a empréstimos de múltiplos exemplares, devoluções parciais, histórico de devoluções e melhorias no controle de estoque, reservas e relatórios.

A atualização da instalação existente deve ser realizada após a validação da migração com uma cópia do banco de produção.
