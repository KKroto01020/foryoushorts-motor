"""Planos do ForYouShorts: preço mensal e créditos (1 crédito = 1 vídeo)."""

_BASE = ["Narração e legenda sincronizada", "Imagens com zoom lento",
         "Baixe e poste onde quiser"]

# "premium": quantos vídeos por mês podem usar voz ou estilo premium
PLANOS = {
    "essencial": {"id": "essencial", "nome": "Essencial", "preco_brl": 49.90,
                  "creditos": 16, "premium": 0, "descricao": "16 vídeos por mês, 4 por semana",
                  "em_breve": True, "itens": ["16 vídeos por mês, 4 por semana", "15 estilos visuais (sem os 4 realistas)"] + _BASE},
    "diario": {"id": "diario", "nome": "Diário", "preco_brl": 77.00,
               "creditos": 30, "premium": 0, "destaque": True,
               "descricao": "30 vídeos por mês, 1 por dia",
               "em_breve": True, "itens": ["30 vídeos por mês, 1 por dia", "15 estilos visuais (sem os 4 realistas)"] + _BASE},
    "pro": {"id": "pro", "nome": "Pro", "preco_brl": 127.00,
            "creditos": 60, "premium": 20, "em_breve": True,
            "descricao": "60 vídeos por mês, 2 por dia",
            "itens": ["60 vídeos por mês, 2 por dia",
                      "Até 20 vídeos com os 4 estilos realistas premium"] + _BASE},
    "master": {"id": "master", "nome": "Master", "preco_brl": 177.00,
               "creditos": 90, "premium": 30, "em_breve": True,
               "descricao": "90 vídeos por mês, 3 por dia",
               "itens": ["90 vídeos por mês, 3 por dia",
                         "Até 30 vídeos com os 4 estilos realistas premium"] + _BASE},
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
