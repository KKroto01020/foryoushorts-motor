#!/usr/bin/env python3
"""Motor do ForYouShorts — API + fila de geração + contas/créditos + Asaas.

Rodar:  python3 app.py            (porta 8765, ou PORT no .env)
Testar: curl localhost:8765/saude

Rotas:
  GET  /saude              estado do motor e dos provedores
  GET  /catalogo           12 vozes, 12 estilos, nichos
  GET  /planos             planos e créditos
  POST /auth/cadastro      {nome, email, senha} -> {token, usuario}
  POST /auth/login         {email, senha} -> {token, usuario}
  POST /auth/sair          (Bearer) encerra a sessão
  GET  /me                 (Bearer) usuário, plano e créditos
  GET  /me/videos          (Bearer) vídeos do usuário
  POST /assinatura         (Bearer) {plano} -> link de pagamento Asaas
  POST /assinatura/cancelar (Bearer)
  POST /webhooks/asaas     avisos de pagamento do Asaas (libera créditos)
  POST /jobs               cria job {tema, nicho, voz, estilo, duracao, legenda}
  GET  /jobs               lista os últimos jobs (do usuário, se logado)
  GET  /jobs/<id>          status do job
  GET  /jobs/<id>/video    baixa o mp4 quando pronto

EXIGIR_LOGIN=0 (padrão local): /jobs funciona sem login, como teste.
EXIGIR_LOGIN=1 (produção): /jobs exige login e debita 1 crédito;
se o job terminar em erro, o crédito volta.
Fila: 1 geração por vez (thread única), status salvo em SQLite.
"""
import json
import os
import sqlite3
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)


def carregar_env():
    caminho = os.path.join(BASE, ".env")
    if os.path.exists(caminho):
        for linha in open(caminho, encoding="utf-8"):
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                os.environ.setdefault(chave.strip(), valor.strip())


carregar_env()

import asaas             # noqa: E402
import catalogo          # noqa: E402
import contas            # noqa: E402
import pipeline          # noqa: E402
import planos            # noqa: E402
import provedores        # noqa: E402

DADOS = os.environ.get("MOTOR_DADOS_DIR") or os.path.join(BASE, "dados")
PASTA_JOBS = os.path.join(DADOS, "jobs")
os.makedirs(PASTA_JOBS, exist_ok=True)
BANCO = os.path.join(DADOS, "motor.db")
TRAVA = threading.Lock()


def exigir_login():
    return os.environ.get("EXIGIR_LOGIN", "0").strip() == "1"


def banco():
    con = sqlite3.connect(BANCO)
    con.row_factory = sqlite3.Row
    return con


def iniciar_banco():
    with banco() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, tema TEXT, nicho TEXT, voz TEXT, estilo TEXT,
            duracao INTEGER, legenda INTEGER, status TEXT, etapa TEXT,
            roteiro TEXT, video TEXT, duracao_video REAL,
            custo_estimado_brl REAL, custo_real_brl REAL, erro TEXT,
            criado_em REAL, atualizado_em REAL)""")
        colunas = {l["name"] for l in con.execute("PRAGMA table_info(jobs)")}
        if "usuario_id" not in colunas:
            con.execute("ALTER TABLE jobs ADD COLUMN usuario_id INTEGER")
        if "credito_debitado" not in colunas:
            con.execute("ALTER TABLE jobs ADD COLUMN credito_debitado INTEGER DEFAULT 0")
        contas.criar_tabelas(con)


def atualizar(job_id, **campos):
    campos["atualizado_em"] = time.time()
    sql = ", ".join(f"{k}=?" for k in campos)
    with TRAVA, banco() as con:
        con.execute(f"UPDATE jobs SET {sql} WHERE id=?", (*campos.values(), job_id))


def buscar(job_id):
    with banco() as con:
        linha = con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return dict(linha) if linha else None


def job_publico(job):
    if not job:
        return None
    return {
        "id": job["id"], "tema": job["tema"], "nicho": job["nicho"],
        "voz": job["voz"], "estilo": job["estilo"], "duracao": job["duracao"],
        "legenda": bool(job["legenda"]), "status": job["status"], "etapa": job["etapa"],
        "roteiro": json.loads(job["roteiro"]) if job["roteiro"] else None,
        "video_pronto": job["status"] == "pronto",
        "video_url": f"/jobs/{job['id']}/video" if job["status"] == "pronto" else None,
        "duracao_video": job["duracao_video"],
        "custo_estimado_brl": job["custo_estimado_brl"],
        "custo_real_brl": job["custo_real_brl"],
        "erro": job["erro"],
        "criado_em": job["criado_em"],
    }


# ------------------------------------------------------------------- fila
def processar(job):
    job_id = job["id"]
    pasta = os.path.join(PASTA_JOBS, job_id)
    os.makedirs(pasta, exist_ok=True)
    voz = catalogo.voz_por_id(job["voz"])
    estilo = catalogo.estilo_por_id(job["estilo"])
    custo_real = 0.0
    try:
        n_frases = 5 if job["duracao"] <= 35 else 6 if job["duracao"] <= 50 else 8

        atualizar(job_id, status="gerando", etapa="roteiro")
        frases, custo = provedores.gerar_roteiro(job["tema"], job["nicho"], n_frases)
        custo_real += custo
        caracteres = sum(len(f) for f in frases)
        atualizar(job_id, roteiro=json.dumps(frases, ensure_ascii=False),
                  custo_estimado_brl=provedores.custo_estimado(voz, estilo, len(frases), caracteres))

        atualizar(job_id, etapa="imagens")
        imagens = []
        for i, frase in enumerate(frases):
            destino = os.path.join(pasta, f"cena{i + 1}.jpg")
            arquivo, custo = provedores.gerar_imagem(frase, estilo, i, destino)
            custo_real += custo
            imagens.append(arquivo)

        atualizar(job_id, etapa="voz")
        audios = []
        for i, frase in enumerate(frases):
            destino = os.path.join(pasta, f"frase{i + 1}.mp3")
            arquivo, custo = provedores.gerar_voz(frase, voz, destino)
            custo_real += custo
            audios.append(arquivo)

        atualizar(job_id, etapa="montagem")
        video, duracao_video = pipeline.montar(
            frases, imagens, audios, voz, pasta, com_legenda=bool(job["legenda"]))

        atualizar(job_id, status="pronto", etapa="pronto", video=video,
                  duracao_video=duracao_video, custo_real_brl=round(custo_real, 2), erro=None)
    except Exception as e:  # erro fica registrado, crédito volta, fila continua
        with TRAVA, banco() as con:
            atual = con.execute("SELECT usuario_id, credito_debitado FROM jobs WHERE id=?",
                                (job_id,)).fetchone()
            if atual and atual["usuario_id"] and atual["credito_debitado"]:
                contas.estornar_credito(con, atual["usuario_id"])
                con.execute("UPDATE jobs SET credito_debitado=0 WHERE id=?", (job_id,))
        atualizar(job_id, status="erro", etapa="erro", erro=str(e)[:500],
                  custo_real_brl=round(custo_real, 2))


def trabalhador():
    """1 geração por vez: pega o job mais antigo na fila."""
    while True:
        with banco() as con:
            linha = con.execute(
                "SELECT * FROM jobs WHERE status='na_fila' ORDER BY criado_em LIMIT 1"
            ).fetchone()
        if linha:
            processar(dict(linha))
        else:
            time.sleep(0.5)


# -------------------------------------------------------------------- API
class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def responder(self, codigo, objeto):
        corpo = json.dumps(objeto, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def token(self):
        cabecalho = self.headers.get("Authorization", "")
        return cabecalho[7:].strip() if cabecalho.lower().startswith("bearer ") else None

    def usuario_atual(self):
        """Usuário do Bearer, ou None se não veio token. Token inválido = erro."""
        token = self.token()
        if not token:
            return None
        with banco() as con:
            usuario = contas.usuario_por_token(con, token)
        if not usuario:
            raise contas.ErroConta("sessão inválida ou vencida, faça login de novo", 401)
        return usuario

    def usuario_obrigatorio(self):
        usuario = self.usuario_atual()
        if not usuario:
            raise contas.ErroConta("faça login para continuar", 401)
        return usuario

    def pode_ver(self, job, usuario):
        """Dono vê o seu; em modo local (sem exigir login) qualquer um vê."""
        if not exigir_login():
            return True
        return bool(usuario) and job.get("usuario_id") == usuario["id"]

    def ler_json(self):
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(tamanho) or b"{}")
        except (ValueError, json.JSONDecodeError):
            raise contas.ErroConta("JSON inválido") from None

    # -------------------------------------------------------------- GET
    def do_GET(self):
        caminho = self.path.split("?")[0].rstrip("/") or "/"
        try:
            if caminho == "/saude":
                with banco() as con:
                    na_fila = con.execute(
                        "SELECT COUNT(*) c FROM jobs WHERE status='na_fila'").fetchone()["c"]
                    gerando = con.execute(
                        "SELECT COUNT(*) c FROM jobs WHERE status='gerando'").fetchone()["c"]
                return self.responder(200, {"ok": True, "na_fila": na_fila,
                                            "gerando": gerando,
                                            "provedores": provedores.estado_provedores()})
            if caminho == "/catalogo":
                return self.responder(200, catalogo.catalogo_publico())
            if caminho == "/planos":
                return self.responder(200, {"planos": planos.planos_publicos()})
            if caminho == "/me":
                usuario = self.usuario_obrigatorio()
                return self.responder(200, {"usuario": contas.usuario_publico(usuario)})
            if caminho == "/me/videos":
                usuario = self.usuario_obrigatorio()
                with banco() as con:
                    linhas = con.execute(
                        "SELECT * FROM jobs WHERE usuario_id=? ORDER BY criado_em DESC"
                        " LIMIT 100", (usuario["id"],)).fetchall()
                return self.responder(200, {"videos": [job_publico(dict(l)) for l in linhas]})
            if caminho == "/jobs":
                usuario = self.usuario_atual()
                if exigir_login() and not usuario:
                    raise contas.ErroConta("faça login para continuar", 401)
                with banco() as con:
                    if usuario:
                        linhas = con.execute(
                            "SELECT * FROM jobs WHERE usuario_id=? ORDER BY criado_em DESC"
                            " LIMIT 50", (usuario["id"],)).fetchall()
                    else:
                        linhas = con.execute(
                            "SELECT * FROM jobs ORDER BY criado_em DESC LIMIT 50").fetchall()
                return self.responder(200, {"jobs": [job_publico(dict(l)) for l in linhas]})
            partes = caminho.split("/")
            if len(partes) == 3 and partes[1] == "jobs":
                job = buscar(partes[2])
                if not job or not self.pode_ver(job, self.usuario_atual()):
                    return self.responder(404, {"erro": "job não encontrado"})
                return self.responder(200, job_publico(job))
            if len(partes) == 4 and partes[1] == "jobs" and partes[3] == "video":
                job = buscar(partes[2])
                if not job or not self.pode_ver(job, self.usuario_atual()):
                    return self.responder(404, {"erro": "job não encontrado"})
                if job["status"] != "pronto" or not job["video"] \
                        or not os.path.exists(job["video"]):
                    return self.responder(404, {"erro": "vídeo ainda não está pronto"})
                tamanho = os.path.getsize(job["video"])
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Disposition",
                                 f'attachment; filename="{job["id"]}.mp4"')
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(tamanho))
                self.end_headers()
                with open(job["video"], "rb") as f:
                    while True:
                        bloco = f.read(1 << 20)
                        if not bloco:
                            break
                        self.wfile.write(bloco)
                return
            return self.responder(404, {"erro": "rota não encontrada"})
        except contas.ErroConta as e:
            return self.responder(e.codigo, {"erro": str(e)})

    # ------------------------------------------------------------- POST
    def do_POST(self):
        caminho = self.path.split("?")[0].rstrip("/") or "/"
        try:
            if caminho == "/auth/cadastro":
                dados = self.ler_json()
                with TRAVA, banco() as con:
                    token, usuario = contas.cadastrar(
                        con, dados.get("nome"), dados.get("email"), dados.get("senha"))
                return self.responder(201, {"token": token,
                                            "usuario": contas.usuario_publico(usuario)})
            if caminho == "/auth/login":
                dados = self.ler_json()
                with TRAVA, banco() as con:
                    token, usuario = contas.login(
                        con, dados.get("email"), dados.get("senha"))
                return self.responder(200, {"token": token,
                                            "usuario": contas.usuario_publico(usuario)})
            if caminho == "/auth/sair":
                with TRAVA, banco() as con:
                    contas.sair(con, self.token())
                return self.responder(200, {"ok": True})
            if caminho == "/assinatura":
                return self.criar_assinatura()
            if caminho == "/assinatura/cancelar":
                return self.cancelar_assinatura()
            if caminho == "/webhooks/asaas":
                return self.webhook_asaas()
            if caminho == "/jobs":
                return self.criar_job()
            return self.responder(404, {"erro": "rota não encontrada"})
        except contas.ErroConta as e:
            return self.responder(e.codigo, {"erro": str(e)})

    def criar_job(self):
        dados = self.ler_json()
        usuario = self.usuario_atual()
        if exigir_login() and not usuario:
            raise contas.ErroConta("faça login para gerar vídeo", 401)

        tema = str(dados.get("tema", "")).strip()
        nicho = str(dados.get("nicho", "terror")).strip()
        voz_id = str(dados.get("voz", "narrador-sombrio")).strip()
        estilo_id = str(dados.get("estilo", "camera-de-seguranca")).strip()
        try:
            duracao = int(dados.get("duracao", 45))
        except (TypeError, ValueError):
            raise contas.ErroConta("duracao deve ser número de segundos") from None
        legenda = 1 if dados.get("legenda", True) else 0

        if not tema:
            raise contas.ErroConta("tema é obrigatório")
        if nicho not in catalogo.NICHOS:
            raise contas.ErroConta(f"nicho inválido, use um de {catalogo.NICHOS}")
        if not catalogo.voz_por_id(voz_id):
            raise contas.ErroConta("voz inválida, veja GET /catalogo")
        if not catalogo.estilo_por_id(estilo_id):
            raise contas.ErroConta("estilo inválido, veja GET /catalogo")
        if not 15 <= duracao <= 90:
            raise contas.ErroConta("duracao entre 15 e 90 segundos")

        job_id = uuid.uuid4().hex[:12]
        agora = time.time()
        with TRAVA, banco() as con:
            debitado = 0
            if usuario:
                if not contas.debitar_credito(con, usuario["id"]):
                    raise contas.ErroConta(
                        "sem créditos: assine um plano para gerar vídeos", 402)
                debitado = 1
            con.execute(
                "INSERT INTO jobs (id, tema, nicho, voz, estilo, duracao, legenda,"
                " status, etapa, criado_em, atualizado_em, usuario_id, credito_debitado)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, tema, nicho, voz_id, estilo_id, duracao, legenda,
                 "na_fila", "na_fila", agora, agora,
                 usuario["id"] if usuario else None, debitado))
        return self.responder(201, job_publico(buscar(job_id)))

    # ----------------------------------------------------------- Asaas
    def criar_assinatura(self):
        usuario = self.usuario_obrigatorio()
        dados = self.ler_json()
        plano = planos.plano_por_id(dados.get("plano"))
        if not plano:
            raise contas.ErroConta(
                "plano inválido, use um de " + ", ".join(planos.PLANOS))
        if not asaas.configurado():
            return self.responder(
                503, {"erro": "pagamento ainda não ligado: falta conta Asaas"})
        try:
            cliente_id = usuario.get("asaas_customer_id")
            if not cliente_id:
                existente = asaas.buscar_cliente_por_email(usuario["email"])
                cliente = existente or asaas.criar_cliente(usuario["nome"],
                                                           usuario["email"])
                cliente_id = cliente["id"]
            assinatura_id = usuario.get("asaas_subscription_id")
            status = usuario.get("assinatura_status") or ""
            if assinatura_id and usuario.get("plano") == plano["id"] \
                    and status != "cancelada":
                assinatura = asaas.buscar_assinatura(assinatura_id)  # reusa a atual
                status = assinatura.get("status", status)
            else:
                assinatura = asaas.criar_assinatura(cliente_id, plano, usuario["email"])
                assinatura_id = assinatura["id"]
                status = assinatura.get("status", "ACTIVE")
            invoice_url, status_fatura = None, None
            try:
                invoice_url, status_fatura = asaas.fatura_da_assinatura(assinatura_id)
            except asaas.ErroAsaas:
                pass  # assinatura criada; link aparece na próxima chamada
        except asaas.ErroAsaas as e:
            return self.responder(502, {"erro": str(e)})
        with TRAVA, banco() as con:
            con.execute(
                "UPDATE usuarios SET asaas_customer_id=?, asaas_subscription_id=?,"
                " plano=?, assinatura_status=? WHERE id=?",
                (cliente_id, assinatura_id, plano["id"],
                 "ativa" if status_fatura in ("CONFIRMED", "RECEIVED") else "pendente",
                 usuario["id"]))
        return self.responder(201, {
            "plano": plano["id"], "plano_nome": plano["nome"],
            "preco_brl": plano["preco_brl"], "creditos": plano["creditos"],
            "assinatura_id": assinatura_id, "status": status,
            "status_fatura": status_fatura, "invoiceUrl": invoice_url,
        })

    def cancelar_assinatura(self):
        usuario = self.usuario_obrigatorio()
        if not asaas.configurado():
            return self.responder(
                503, {"erro": "pagamento ainda não ligado: falta conta Asaas"})
        if not usuario.get("asaas_subscription_id"):
            raise contas.ErroConta("você não tem assinatura para cancelar")
        try:
            asaas.cancelar_assinatura(usuario["asaas_subscription_id"])
        except asaas.ErroAsaas as e:
            return self.responder(502, {"erro": str(e)})
        with TRAVA, banco() as con:
            contas.marcar_assinatura_cancelada(con, usuario)
        return self.responder(200, {"ok": True, "assinatura_status": "cancelada"})

    def _usuario_do_evento(self, con, objeto):
        """Acha o usuário pelo id da assinatura, do cliente ou pelo e-mail."""
        for coluna, chave in (("asaas_subscription_id", "subscription"),
                              ("asaas_customer_id", "customer")):
            valor = objeto.get(chave)
            if valor:
                linha = con.execute(f"SELECT * FROM usuarios WHERE {coluna}=?",
                                    (valor,)).fetchone()
                if linha:
                    return dict(linha)
        if objeto.get("id"):  # evento de assinatura: o id é o da assinatura
            linha = con.execute(
                "SELECT * FROM usuarios WHERE asaas_subscription_id=?",
                (objeto["id"],)).fetchone()
            if linha:
                return dict(linha)
        return contas.usuario_por_email(con, objeto.get("externalReference"))

    def webhook_asaas(self):
        esperado = os.environ.get("ASAAS_WEBHOOK_TOKEN", "").strip()
        if esperado and self.headers.get("asaas-access-token", "") != esperado:
            return self.responder(401, {"erro": "token do webhook inválido"})
        dados = self.ler_json()
        evento = str(dados.get("event", ""))
        with TRAVA, banco() as con:
            if evento in ("PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"):
                pagamento = dados.get("payment") or {}
                usuario = self._usuario_do_evento(con, pagamento)
                if not usuario:
                    return self.responder(200, {"ok": True, "ignorado": "usuário não achado"})
                plano = planos.plano_por_id(usuario.get("plano")) \
                    or planos.plano_por_valor(pagamento.get("value"))
                if not plano:
                    return self.responder(200, {"ok": True, "ignorado": "plano não achado"})
                creditou = contas.creditar_pagamento(
                    con, pagamento.get("id"), usuario, plano,
                    pagamento.get("value"), pagamento.get("status") or evento)
                return self.responder(200, {"ok": True, "creditou": creditou,
                                            "plano": plano["id"],
                                            "creditos": plano["creditos"] if creditou else 0})
            if evento in ("SUBSCRIPTION_DELETED", "SUBSCRIPTION_INACTIVATED"):
                assinatura = dados.get("subscription") or {}
                usuario = self._usuario_do_evento(con, assinatura)
                if usuario:
                    contas.marcar_assinatura_cancelada(con, usuario)
                return self.responder(200, {"ok": True, "assinatura_status": "cancelada"})
        return self.responder(200, {"ok": True, "ignorado": evento or "sem evento"})


def main():
    iniciar_banco()
    # job que ficou "gerando" numa queda volta para a fila
    with banco() as con:
        con.execute("UPDATE jobs SET status='na_fila', etapa='na_fila' WHERE status='gerando'")
    threading.Thread(target=trabalhador, daemon=True).start()
    porta = int(os.environ.get("PORT", "8765"))
    servidor = ThreadingHTTPServer(("0.0.0.0", porta), Manipulador)
    print(f"Motor no ar: http://localhost:{porta}  (GET /saude, GET /catalogo, POST /jobs)")
    servidor.serve_forever()


if __name__ == "__main__":
    main()
