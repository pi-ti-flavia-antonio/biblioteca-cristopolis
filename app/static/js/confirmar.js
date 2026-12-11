
// Pede confirmação antes de enviar um formulário marcado com data-confirmar.
// A pergunta aparece numa caixa com os botões "Sim" e "Não". Esc também cancela.
(function () {
    "use strict";

    var caixa = document.getElementById("caixa-confirmacao");
    if (!caixa) { return; }

    var titulo = document.getElementById("confirmacao-titulo");
    var detalhe = document.getElementById("confirmacao-detalhe");
    var botaoSim = document.getElementById("confirmacao-sim");
    var botaoNao = document.getElementById("confirmacao-nao");
    var pendente = null;

    function obterDetalhe(formulario) {
        var mensagem = formulario.dataset.confirmarDetalhe || "";

        // Somente formulários de devolução possuem este atributo.
        if (!formulario.hasAttribute("data-devolucao-pendentes")) {
            return mensagem;
        }

        var campoQuantidade = formulario.querySelector(
            '[name="quantidade"]'
        );

        if (!campoQuantidade) {
            return mensagem;
        }

        var quantidade = Number(campoQuantidade.value);

        var quantidadePendente = Number(
            formulario.dataset.devolucaoPendentes
        );

        if (
            !Number.isSafeInteger(quantidade) ||
            !Number.isSafeInteger(quantidadePendente) ||
            quantidade <= 0 ||
            quantidade > quantidadePendente
        ) {
            return mensagem;
        }

        var restante = quantidadePendente - quantidade;

        mensagem += "\n\n";
        mensagem += "Exemplares pendentes: " + quantidadePendente;
        mensagem += "\nQuantidade a devolver: " + quantidade;
        mensagem += "\nRestarão pendentes: " + restante;

        if (restante === 0) {
            mensagem += "\n\nTodos os exemplares serão devolvidos.";
        } else {
            mensagem += "\n\nO empréstimo permanecerá ativo.";
        }

        return mensagem;
    }

    function abrir(formulario, enviador) {
        pendente = { formulario: formulario, enviador: enviador };

        titulo.textContent = formulario.dataset.confirmar;
        detalhe.textContent = obterDetalhe(formulario);
        detalhe.hidden = !detalhe.textContent;

        detalhe.style.whiteSpace = formulario.hasAttribute(
            "data-devolucao-pendentes"
        ) ? "pre-line" : "";

        var perigo = formulario.hasAttribute("data-confirmar-perigo");

        botaoSim.classList.toggle("button--danger", perigo);
        botaoSim.classList.toggle("button--primary", !perigo);

        caixa.showModal();

        (perigo ? botaoNao : botaoSim).focus();
    }

    function enviar(formulario, enviador) {
        formulario.dataset.confirmado = "1";

        if (formulario.requestSubmit) {
            formulario.requestSubmit(enviador || undefined);
        } else {
            formulario.submit();
        }
    }

    document.addEventListener("submit", function (evento) {
        var formulario = evento.target;

        if (!formulario.matches || !formulario.matches("form[data-confirmar]")) { return; }

        if (formulario.dataset.confirmado) {
            delete formulario.dataset.confirmado;
            return;
        }

        // Botões como "Buscar dados" não salvam nada, então não pedem confirmação.
        if (evento.submitter && evento.submitter.hasAttribute("data-sem-confirmacao")) { return; }

        evento.preventDefault();

        if (typeof caixa.showModal !== "function") {
            var mensagem = formulario.dataset.confirmar;
            var informacoes = obterDetalhe(formulario);

            if (formulario.hasAttribute("data-devolucao-pendentes") && informacoes) {
                mensagem += "\n\n" + informacoes;
            }

            if (window.confirm(mensagem)) {
                enviar(formulario, evento.submitter);
            }

            return;
        }

        abrir(formulario, evento.submitter);
    });

    botaoSim.addEventListener("click", function () {
        var escolhido = pendente;
        pendente = null;
        caixa.close();

        if (escolhido) {
            enviar(escolhido.formulario, escolhido.enviador);
        }
    });

    // "Não" e a tecla Esc fecham a caixa sem enviar nada.
    botaoNao.addEventListener("click", function () {
        pendente = null;
        caixa.close();
    });

    caixa.addEventListener("cancel", function () {
        pendente = null;
    });
})();
