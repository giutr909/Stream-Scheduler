class UserError(Exception):
    """Erro com mensagem segura para mostrar ao usuário (vira HTTP 400).

    Outras exceções não têm a mensagem exposta pela API.
    """
