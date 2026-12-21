"""Agendamento pelo Zernio de CADA cliente (a chave é dele, não do ForYouShorts).

A chave fica criptografada no banco (precisa de CHAVE_SEGREDO) e nunca volta
para o navegador nem aparece em erro.
"""
import base64
import hashlib
import json
import os
import urllib.error
import urllib.request

REDES = ("tiktok", "instagram", "youtube")


class ErroZernio(Exception):
    pass


def _cofre():
    segredo = os.environ.get("CHAVE_SEGREDO", "").strip()
    if not segredo:
        return None
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        return None
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(segredo.encode()).digest()))


def disponivel():
    return _cofre() is not None


def cifrar(chave):
    return _cofre().encrypt(chave.encode()).decode()


def decifrar(guardada):
    try:
        return _cofre().decrypt(guardada.encode()).decode()
    except Exception:
        raise ErroZernio("não consegui ler sua chave, conecte o Zernio de novo") from None


def _pedir(chave, metodo, caminho, corpo=None, extra=None):
    base = os.environ.get("ZERNIO_BASE_URL", "https://zernio.com/api/v1").rstrip("/")
    req = urllib.request.Request(
        base + caminho, method=metodo,
        data=json.dumps(corpo).encode() if corpo is not None else None,
        headers=dict({"Authorization": f"Bearer {chave}",
                      "Content-Type": "application/json",
                      "User-Agent": "ForYouShorts"}, **(extra or {})))
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            erro = json.loads(e.read())
            detalhe = " ".join(str(erro.get(k, "")) for k in ("error", "code")).strip()[:200]
        except Exception:
            detalhe = ""
        detalhe = detalhe.replace(chave, "***")
        if e.code == 401:
            raise ErroZernio("o Zernio recusou sua chave, confira e conecte de novo") from None
        if e.code == 403:
            raise ErroZernio("o Zernio não deixou agendar. Confira se sua chave é de leitura "
                             "e escrita (Read & write)" + (f". Resposta: {detalhe}" if detalhe else "")) from None
        raise ErroZernio(f"Zernio respondeu erro {e.code}: {detalhe}") from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        raise ErroZernio("não consegui falar com o Zernio, tente de novo") from None


def contas(chave):
    return [{"id": c["_id"], "rede": c.get("platform"),
             "usuario": c.get("username") or c.get("displayName") or ""}
            for c in _pedir(chave, "GET", "/accounts").get("accounts", [])
            if c.get("platform") in REDES]


def enviar_video(chave, arquivo):
    """Sobe o mp4 para o Zernio e devolve o endereço público dele."""
    dados = _pedir(chave, "POST", "/media/presign",
                   {"filename": "short.mp4", "contentType": "video/mp4",
                    "size": os.path.getsize(arquivo)})
    with open(arquivo, "rb") as f:
        req = urllib.request.Request(dados["uploadUrl"], data=f.read(), method="PUT",
                                     headers={"Content-Type": "video/mp4"})
    try:
        urllib.request.urlopen(req, timeout=300).close()
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ErroZernio("o envio do vídeo ao Zernio falhou, tente de novo") from None
    return dados["publicUrl"]


def agendar(chave, url_video, quando, legenda, titulo, escolhidas, tiktok, pedido_id):
    alvos = []
    corpo = {"content": legenda, "mediaItems": [{"type": "video", "url": url_video}],
             "scheduledFor": quando, "timezone": "America/Sao_Paulo"}
    for conta in escolhidas:
        alvo = {"platform": conta["rede"], "accountId": conta["id"]}
        if conta["rede"] == "youtube":
            alvo["platformSpecificData"] = {"title": titulo, "visibility": "public",
                                            "madeForKids": False,
                                            "containsSyntheticMedia": True}
        elif conta["rede"] == "instagram":
            alvo["platformSpecificData"] = {"isAiGenerated": True}
        else:
            corpo["tiktokSettings"] = {
                "privacy_level": tiktok["privacidade"],
                "allow_comment": bool(tiktok.get("comentario")),
                "allow_duet": bool(tiktok.get("dueto")),
                "allow_stitch": bool(tiktok.get("costura")),
                "content_preview_confirmed": True, "express_consent_given": True,
                "video_made_with_ai": True}
        alvos.append(alvo)
    corpo["platforms"] = alvos
    return _pedir(chave, "POST", "/posts", corpo, {"Idempotency-Key": pedido_id})
