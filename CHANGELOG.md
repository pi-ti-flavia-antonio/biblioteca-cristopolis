# Mudanças do sistema

Os números seguem o formato `maior.menor.correção`. A versão aparece no menu do sistema, embaixo do botão **Sair**.

## 1.1.0 (dezembro de 2026)

### Novidades
- Tipo de usuário **instituição**: usa o CNPJ (opcional, inclusive o formato novo com letras) no lugar do CPF e tem o campo **Representante da instituição**, para um servidor dela autorizado a fazer empréstimos. Não precisa ser o representante legal.
- **Professores** e **instituições** não têm limite de livros e têm **30 dias** para devolver. Os demais continuam com 15 dias e até 2 livros.
- O CNPJ aparece quase todo escondido, como o CPF. Só aparece inteiro na edição do cadastro.
- A busca de usuários encontra também pelo CNPJ e pelo nome do representante.
- O menu mostra a versão do sistema.

### Correções
- A troca antiga do prazo de 30 para 15 dias rodava a cada abertura do sistema. Agora roda uma vez só e não mexe em professores nem em instituições.

### Para atualizar um computador que já usa o sistema
- Copie antes a pasta de dados (`%LOCALAPPDATA%\BibliotecaCristopolis\data`) para um pendrive.
- Gere o executável do sistema de novo. O do backup não mudou.
- Na primeira abertura, o banco ganha sozinho os campos novos. Os empréstimos já registrados mantêm a data de devolução que tinham.

## 1.0.0 (17 de novembro de 2026)

Primeira versão entregue à biblioteca: livros, usuários, empréstimos, devoluções, reservas, relatórios em PDF, login com recuperação de senha por e-mail, foto e número de carteirinha dos usuários e backup criptografado no Google Drive.
