
# Mudanças do sistema

Os números seguem o formato `maior.menor.correção`. A versão aparece no menu do sistema, embaixo do botão **Sair**.

## 1.2.0 (11 de dezembro de 2026)

### Novidades

- Empréstimo de múltiplos exemplares de um mesmo título em uma única operação.
- Campo para selecionar a quantidade de exemplares no formulário de empréstimo.
- Devoluções parciais e definitivas, permitindo devolver apenas parte dos exemplares emprestados.
- Histórico individual das operações de devolução, armazenado no banco de dados.
- Identificação de empréstimos parcialmente devolvidos.
- Exibição das quantidades emprestadas, devolvidas e pendentes nas telas de consulta.
- Janela de confirmação de devolução com a quantidade a devolver e o total que permanecerá pendente.

### Melhorias

- Controle de estoque baseado na quantidade de exemplares, e não apenas no número de registros de empréstimos.
- Limite de dois exemplares pendentes para usuários comuns, independentemente da quantidade de operações realizadas.
- Professores e instituições continuam sem limite por usuário, respeitando a disponibilidade do acervo.
- Liberação automática do limite de empréstimos conforme os exemplares são devolvidos.
- Integração das devoluções parciais com a fila de reservas.
- Sinalização de múltiplas reservas conforme a quantidade de exemplares disponíveis.
- Atualização do painel inicial para apresentar o total de exemplares emprestados e atrasados.
- Atualização dos relatórios por período e de atrasos.
- Relatórios em PDF com quantidades emprestadas, devolvidas e pendentes.
- Totalização de exemplares emprestados por categoria.

### Banco de dados

- Adição das colunas `quantidade` e `quantidade_devolvida` à tabela `emprestimo`.
- Criação da tabela `devolucao_emprestimo` para armazenar o histórico das devoluções.
- Migração automática dos bancos de versões anteriores.
- Preservação dos empréstimos antigos como registros individuais de um exemplar.
- Recuperação do histórico das devoluções antigas quando a data original estiver disponível.
- Controle da versão interna do banco por meio do `PRAGMA user_version`, atualizado para 3.
- Prevenção de duplicidades no histórico durante a migração.
- Utilização de transações nas operações de empréstimos e devoluções.

### Testes e validação

- 29 novos testes de empréstimos múltiplos e devoluções parciais.
- 15 novos testes de migração do banco de dados.
- 6 novos testes de integração com reservas.
- 5 novos testes de recuperação do histórico de devoluções.
- Total de 700 testes automatizados aprovados.
- Validação manual dos empréstimos múltiplos, devoluções parciais e definitivas.
- Validação visual dos relatórios em PDF.

### Para atualizar um computador que já usa o sistema

- Feche o sistema antes de iniciar a atualização.
- Faça uma cópia de segurança da pasta `%LOCALAPPDATA%\BibliotecaCristopolis`.
- Preserve o banco de dados, a chave de criptografia e as configurações de backup.
- Valide a migração utilizando uma cópia do banco existente.
- Gere novamente o executável do sistema.
- Substitua os arquivos da instalação anterior pelos arquivos da nova versão.
- Na primeira abertura, o banco será atualizado automaticamente.
- Confira os cadastros, empréstimos, devoluções, reservas e estoque.
- Verifique o funcionamento da rotina de backup.

Nunca substitua o banco de dados da biblioteca pelo banco utilizado durante o desenvolvimento.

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
- Na primeira abertura, o banco ganha sozinho os campos novos. Os empréstimos já registrados mantêm a data de devolução que tinham, ressalvada a migração do prazo descrita acima.

## 1.0.0 (17 de novembro de 2026)

Primeira versão entregue à biblioteca: livros, usuários, empréstimos, devoluções, reservas, relatórios em PDF, login com recuperação de senha por e-mail, foto e número de carteirinha dos usuários e backup criptografado no Google Drive.
