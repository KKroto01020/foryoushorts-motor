"""Pagamento recorrente via Asaas (Pix + cartão). Pronto, mas desligado
enquanto ASAAS_API_KEY estiver vazia no .env: nada é chamado sem chave.

Produção: ASAAS_BASE_URL=https://api.asaas.com/v3
Teste:    ASAAS_BASE_URL=https://api-sandbox.asaas.com/v3  (conta sandbox)
A chave vai só no cabeçalho access_token e nunca aparece em erro nem log.
"""
import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request


class ErroAsaas(Exception):
    pass


def _config(nome, padrao=""):
    return os.environ.get(nome, padrao).strip()


def configurado():
    return bool(_config("ASAAS_API_KEY"))


def base_url():
    return _config("ASAAS_BASE_URL", "https://api.asaas.com/v3").rstrip("/")


def _pedir(metodo, caminho, corpo=None):
    chave = _config("ASAAS_API_KEY")
    if not chave:
        raise ErroAsaas("pagamento ainda não ligado: falta conta Asaas")
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(
        base_url() + caminho, data=dados, method=metodo,
        headers={"access_token": chave, "Content-Type": "application/json",
                 "User-Agent": "ForYouShorts"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            texto = r.read().decode("utf-8", "replace")
            return json.loads(texto) if texto else {}
    except urllib.error.HTTPError as e:
        detalhe = ""
        try:
            erros = json.loads(e.read().decode("utf-8", "replace")).get("errors") or []
            detalhe = "; ".join(str(x.get("description", "")) for x in erros)[:200]
        except Exception:
            pass
        raise ErroAsaas(f"Asaas respondeu erro HTTP {e.code}"
                        + (f": {detalhe}" if detalhe else "")) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ErroAsaas("não consegui falar com o Asaas, tente de novo") from None


def criar_cliente(nome, email):
    return _pedir("POST", "/customers",
                  {"name": nome, "email": email, "externalReference": email})


def buscar_cliente_por_email(email):
    dados = _pedir("GET", "/customers?email=" + urllib.parse.quote(email))
    itens = dados.get("data") or []
    return itens[0] if itens else None


def buscar_cliente(cliente_id):
    return _pedir("GET", f"/customers/{cliente_id}")


def criar_assinatura(cliente_id, plano, email):
    """Assinatura mensal; UNDEFINED deixa o cliente pagar Pix ou cartão."""
    return _pedir("POST", "/subscriptions", {
        "customer": cliente_id,
        "billingType": "UNDEFINED",
        "value": plano["preco_brl"],
        "nextDueDate": datetime.date.today().isoformat(),
        "cycle": "MONTHLY",
        "description": f"ForYouShorts {plano['nome']} — {plano['creditos']} vídeos por mês",
        "externalReference": email,
    })


def buscar_assinatura(assinatura_id):
    return _pedir("GET", f"/subscriptions/{assinatura_id}")


def fatura_da_assinatura(assinatura_id):
    """Primeira cobrança da assinatura: é ela que tem o invoiceUrl p/ pagar."""
    dados = _pedir("GET", f"/subscriptions/{assinatura_id}/payments?limit=1")
    itens = dados.get("data") or []
    if not itens:
        return None, None
    return itens[0].get("invoiceUrl"), itens[0].get("status")


def cancelar_assinatura(assinatura_id):
    return _pedir("DELETE", f"/subscriptions/{assinatura_id}")
