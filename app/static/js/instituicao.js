// No cadastro de usuário, quando o tipo é "instituição", troca o CPF pelo CNPJ e mostra o representante.
(function () {
    var tipo = document.getElementById("tipo_usuario");
    var nome = document.querySelector('label[for="nome"]');
    var daInstituicao = document.querySelectorAll("[data-so-instituicao]");
    var daPessoa = document.querySelectorAll("[data-so-pessoa]");
    if (!tipo || !daInstituicao.length) { return; }

    function atualizar() {
        var instituicao = tipo.value === "instituição";
        daInstituicao.forEach(function (bloco) { bloco.hidden = !instituicao; });
        daPessoa.forEach(function (bloco) { bloco.hidden = instituicao; });
        if (nome) { nome.firstChild.textContent = (instituicao ? "Nome da instituição" : "Nome completo") + " "; }
    }

    tipo.addEventListener("change", atualizar);
    atualizar();
})();
