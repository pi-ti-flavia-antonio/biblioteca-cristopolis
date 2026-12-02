import re
import unicodedata
from datetime import date
from urllib.parse import quote


def normalizar(texto):
    """Minúsculas e sem acentos, para comparar textos na busca."""
    if texto is None:
        return ""
    decomposto = unicodedata.normalize("NFD", str(texto))
    sem_acentos = "".join(c for c in decomposto if unicodedata.category(c) != "Mn")
    return sem_acentos.casefold()


def limpar_isbn(texto):
    """Mantém só dígitos e o X final, sem hífens nem espaços."""
    return re.sub(r"[^0-9Xx]", "", texto or "").upper()


def limpar_digitos(texto):
    """Mantém só os dígitos de um texto (CPF, telefone etc.)."""
    return re.sub(r"\D", "", texto or "")


def cpf_valido(digitos):
    """Valida um CPF de 11 dígitos pelo algoritmo oficial de dígitos verificadores."""
    if len(digitos) != 11 or digitos == digitos[0] * 11:
        return False

    def digito_verificador(parcial):
        peso = len(parcial) + 1
        soma = sum(int(d) * (peso - i) for i, d in enumerate(parcial))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    d1 = digito_verificador(digitos[:9])
    d2 = digito_verificador(digitos[:9] + d1)
    return digitos[-2:] == d1 + d2


def formatar_cpf(digitos):
    if not digitos or len(digitos) != 11:
        return digitos or ""
    return f"{digitos[0:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:11]}"


def mascarar_cpf(digitos):
    """Oculta os dígitos do CPF, exibindo somente os dois últimos."""
    if not digitos:
        return ""
    digitos = limpar_digitos(digitos)
    if len(digitos) != 11:
        return "***"
    return f"***.***.***-{digitos[-2:]}"



def limpar_cnpj(texto):
    """Mantém só letras e números do CNPJ, em maiúsculas (o CNPJ novo pode ter letras)."""
    return re.sub(r"[^0-9A-Za-z]", "", texto or "").upper()


def cnpj_valido(cnpj):
    """Valida um CNPJ de 14 caracteres pelos dígitos verificadores.

    Vale para o CNPJ só com números e para o formato novo, com letras nas 12 primeiras posições:
    no cálculo, cada caractere vale o seu código ASCII menos 48.
    """
    if len(cnpj) != 14 or not cnpj.isascii() or not cnpj.isalnum() or not cnpj[12:].isdigit() or cnpj == cnpj[0] * 14:
        return False

    def digito_verificador(parcial):
        soma = sum((ord(c) - 48) * (2 + i % 8) for i, c in enumerate(reversed(parcial)))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    d1 = digito_verificador(cnpj[:12])
    d2 = digito_verificador(cnpj[:12] + d1)
    return cnpj[12:] == d1 + d2


def formatar_cnpj(cnpj):
    if not cnpj or len(cnpj) != 14:
        return cnpj or ""
    return f"{cnpj[0:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:14]}"


def mascarar_cnpj(cnpj):
    """Oculta o CNPJ, exibindo somente os dois últimos dígitos, como no CPF."""
    if not cnpj:
        return ""
    cnpj = limpar_cnpj(cnpj)
    if len(cnpj) != 14:
        return "***"
    return f"**.***.***/****-{cnpj[-2:]}"


def formatar_data(iso):
    """Converte 'aaaa-mm-dd' em 'dd/mm/aaaa' para exibição."""
    if not iso:
        return ""
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def formatar_telefone(digitos):
    if not digitos:
        return ""
    if len(digitos) == 11:
        return f"({digitos[0:2]}) {digitos[2:7]}-{digitos[7:11]}"
    if len(digitos) == 10:
        return f"({digitos[0:2]}) {digitos[2:6]}-{digitos[6:10]}"
    return digitos


def link_whatsapp(telefone, mensagem):
    """Link para abrir uma conversa no WhatsApp com a mensagem já escrita, ou '' se o telefone não for válido."""
    digitos = limpar_digitos(telefone)
    if len(digitos) not in (10, 11):
        return ""
    return f"https://wa.me/55{digitos}?text={quote(mensagem)}"
