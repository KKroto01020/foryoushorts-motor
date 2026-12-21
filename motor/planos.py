"""Planos do ForYouShorts: preço mensal e créditos (1 crédito = 1 vídeo)."""

PLANOS = {
    "essencial": {"id": "essencial", "nome": "Essencial", "preco_brl": 49.90,
                  "creditos": 12, "descricao": "12 vídeos por mês"},
    "diario": {"id": "diario", "nome": "Diário", "preco_brl": 97.00,
               "creditos": 30, "descricao": "30 vídeos por mês, 1 por dia"},
    "pro": {"id": "pro", "nome": "Pro", "preco_brl": 197.00,
            "creditos": 30, "em_breve": True,
            "descricao": "30 vídeos por mês com vozes e estilos premium"},
    "cinema": {"id": "cinema", "nome": "Cinema IA", "preco_brl": 597.00,
               "creditos": 30, "duracao_max": 45, "em_breve": True,
               "descricao": "30 vídeos por mês, de até 45 segundos"},
}


def plano_por_id(plano_id):
    return PLANOS.get(str(plano_id or "").strip().lower())


def plano_por_valor(valor):
    """Acha o plano pelo valor pago (reserva, se o usuário ainda não tem plano)."""
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return None
    for plano in PLANOS.values():
        if abs(plano["preco_brl"] - valor) < 0.01:
            return plano
    return None


def _formatado(preco):
    return "R$ " + f"{preco:.2f}".replace(".", ",")


def planos_publicos():
    return [dict(p, preco_formatado=_formatado(p["preco_brl"])) for p in PLANOS.values()]
