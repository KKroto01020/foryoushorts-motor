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
  POST /jobs               cria job {tema, nicho, voz, estilo, duracao, legenda,
                         + config da série ou serie_id}
  POST /series             cria série (configurações da série)
  GET  /series, /series/<id>  lista/lê séries (+ próxima postagem e prévia -6h)
  PUT  /series/<id>        atualiza a configuração da série
  GET  /jobs               lista os últimos jobs (do usuário, se logado)
  GET  /jobs/<id>          status do job
  GET  /jobs/<id>/video    baixa o mp4 quando pronto

EXIGIR_LOGIN=0 (padrão local): /jobs funciona sem login, como teste.
EXIGIR_LOGIN=1 (produção): /jobs exige login e debita 1 crédito;
se o job terminar em erro, o crédito volta.
Fila: 1 geração por vez (thread única), status salvo em SQLite.
"""
import hashlib
import hmac
import json
import re
import secrets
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
import zernio            # noqa: E402

DADOS = os.environ.get("MOTOR_DADOS_DIR") or os.path.join(BASE, "dados")
PASTA_JOBS = os.path.join(DADOS, "jobs")
os.makedirs(PASTA_JOBS, exist_ok=True)
BANCO = os.path.join(DADOS, "motor.db")
TRAVA = threading.Lock()
CHAVE_VIDEO = secrets.token_bytes(32)  # vale até o motor reiniciar


def assinar_video(job_id):
    """Assinatura do link: o player e o "Baixar" não enviam o login."""
    return hmac.new(CHAVE_VIDEO, job_id.encode(), hashlib.sha256).hexdigest()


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
        if "config_json" not in colunas:
            con.execute("ALTER TABLE jobs ADD COLUMN config_json TEXT")
        con.execute("""CREATE TABLE IF NOT EXISTS series (
            id TEXT PRIMARY KEY, usuario_id INTEGER, nome TEXT,
            config_json TEXT, criado_em REAL, atualizado_em REAL)""")
        contas.criar_tabelas(con)
        if "premium_usados" not in {l["name"] for l in con.execute("PRAGMA table_info(usuarios)")}:
            con.execute("ALTER TABLE usuarios ADD COLUMN premium_usados INTEGER DEFAULT 0")
        if "premium" not in {l["name"] for l in con.execute("PRAGMA table_info(jobs)")}:
            con.execute("ALTER TABLE jobs ADD COLUMN premium INTEGER DEFAULT 0")
        if "plano_assinatura" not in {l["name"] for l in con.execute("PRAGMA table_info(usuarios)")}:
            con.execute("ALTER TABLE usuarios ADD COLUMN plano_assinatura TEXT")
        if "zernio_chave" not in {l["name"] for l in con.execute("PRAGMA table_info(usuarios)")}:
            con.execute("ALTER TABLE usuarios ADD COLUMN zernio_chave TEXT")
        if "agendado_para" not in {l["name"] for l in con.execute("PRAGMA table_info(jobs)")}:
            con.execute("ALTER TABLE jobs ADD COLUMN agendado_para TEXT")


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
        "video_url": f"/jobs/{job['id']}/video?k={assinar_video(job['id'])}" if job["status"] == "pronto" else None,
        "duracao_video": job["duracao_video"],
        "custo_estimado_brl": job["custo_estimado_brl"],
        "custo_real_brl": job["custo_real_brl"],
        "erro": job["erro"],
        "agendado_para": job.get("agendado_para"),
        "criado_em": job["criado_em"],
        "config": json.loads(job["config_json"]) if job.get("config_json") else None,
    }


def _proxima_postagem(horarios):
    """Próximo horário de postagem (Brasília) e prévia 6h antes.

    Agendamento aqui é configuração guardada + cálculo da prévia; postar
    sozinho num canal ainda não existe (nenhum canal conectado ao motor).
    """
    from datetime import datetime, timedelta
    try:
        from zoneinfo import ZoneInfo
        fuso = ZoneInfo("America/Sao_Paulo")
    except Exception:
        return None, None
    agora = datetime.now(fuso)
    candidatos = []
    for h in horarios or []:
        m = re.match(r"^(\d{1,2}):(\d{2})$", str(h or ""))
        if not m:
            continue
        for dia in (0, 1):
            cand = (agora + timedelta(days=dia)).replace(
                hour=int(m.group(1)) % 24, minute=int(m.group(2)) % 60,
                second=0, microsecond=0)
            if cand > agora:
                candidatos.append(cand)
    if not candidatos:
        return None, None
    proxima = min(candidatos)
    return proxima.isoformat(), (proxima - timedelta(hours=6)).isoformat()


def serie_publica(serie):
    config = json.loads(serie["config_json"]) if serie.get("config_json") else {}
    proxima, previa = _proxima_postagem(
        [config.get("horario_postagem_1"), config.get("horario_postagem_2")])
    return {"id": serie["id"], "nome": serie["nome"], "config": config,
            "proxima_postagem": proxima, "previa_em": previa,
            "aviso_previa": "A prévia aparece seis horas antes da postagem.",
            "criado_em": serie["criado_em"]}


def validar_config_serie(dados, base=None):
    """Valida/normaliza a configuração da série (telas de 20/12/2026)."""
    cfg = dict(base or {})
    def texto(chave, limite=300):
        if chave in dados and dados[chave] is not None:
            cfg[chave] = str(dados[chave]).strip()[:limite]
    texto("nome_serie", 120)
    texto("descricao_nicho", 1000)
    texto("roteiro_exemplo", 4000)
    for chave in ("horario_postagem_1", "horario_postagem_2"):
        if chave in dados:
            valor = str(dados[chave] or "").strip()
            if valor and not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", valor):
                raise contas.ErroConta(f"{chave} deve ser HH:MM (Brasília)")
            cfg[chave] = valor
    if "duracao_faixa" in dados and dados["duracao_faixa"]:
        faixa = next((d for d in catalogo.DURACOES_SERIE
                      if d["id"] == dados["duracao_faixa"]), None)
        if not faixa:
            raise contas.ErroConta("duracao_faixa inválida, use 30-40 ou 60-70")
        cfg["duracao_faixa"] = faixa["id"]
    if "nicho_serie" in dados and dados["nicho_serie"]:
        if not catalogo.nicho_serie_por_id(str(dados["nicho_serie"])):
            raise contas.ErroConta("nicho_serie inválido, veja GET /catalogo")
        cfg["nicho_serie"] = str(dados["nicho_serie"])
    if "idioma" in dados and dados["idioma"]:
        if not catalogo.idioma_por_id(str(dados["idioma"])):
            raise contas.ErroConta("idioma inválido, use pt-BR, en-US ou es")
        cfg["idioma"] = str(dados["idioma"])
    if "voz" in dados and dados["voz"]:
        if not catalogo.voz_por_id(str(dados["voz"])):
            raise contas.ErroConta("voz inválida, veja GET /catalogo")
        cfg["voz"] = str(dados["voz"])
    if "estilo" in dados and dados["estilo"]:
        if not catalogo.estilo_por_id(str(dados["estilo"])):
            raise contas.ErroConta("estilo inválido, veja GET /catalogo")
        cfg["estilo"] = str(dados["estilo"])
    if "musicas" in dados and dados["musicas"] is not None:
        musicas = dados["musicas"]
        if isinstance(musicas, str):
            musicas = [musicas]
        if not isinstance(musicas, list):
            raise contas.ErroConta("musicas deve ser uma lista")
        for mid in musicas:
            if not catalogo.musica_por_id(str(mid)):
                raise contas.ErroConta(f"música inválida: {mid}")
        cfg["musicas"] = [str(m) for m in musicas]
    if "volume_musica" in dados and dados["volume_musica"] is not None:
        try:
            volume = int(dados["volume_musica"])
        except (TypeError, ValueError):
            raise contas.ErroConta("volume_musica deve ser número de 0 a 100") from None
        if not 0 <= volume <= 100:
            raise contas.ErroConta("volume_musica entre 0 e 100")
        cfg["volume_musica"] = volume
    if "estilo_legenda" in dados and dados["estilo_legenda"]:
        if not catalogo.legenda_por_id(str(dados["estilo_legenda"])):
            raise contas.ErroConta("estilo_legenda inválido, veja GET /catalogo")
        cfg["estilo_legenda"] = str(dados["estilo_legenda"])
    for chave in ("glitch", "abertura_animada", "legenda"):
        if chave in dados and dados[chave] is not None:
            cfg[chave] = bool(dados[chave])
    return cfg


# ------------------------------------------------------------------- fila
def processar(job):
    job_id = job["id"]
    pasta = os.path.join(PASTA_JOBS, job_id)
    os.makedirs(pasta, exist_ok=True)
    voz = catalogo.voz_por_id(job["voz"])
    estilo = catalogo.estilo_por_id(job["estilo"])
    cfg = json.loads(job["config_json"]) if job.get("config_json") else {}
    custo_real = 0.0
    try:
        faixa = next((d for d in catalogo.DURACOES_SERIE
                      if d["id"] == cfg.get("duracao_faixa")), None)
        n_frases = faixa["frases"] if faixa else (
            5 if job["duracao"] <= 35 else 6 if job["duracao"] <= 50 else 8)

        atualizar(job_id, status="gerando", etapa="roteiro")
        if cfg.get("meu_roteiro"):  # texto do cliente, sem passar pela IA
            frases, custo = provedores.frases_do_roteiro(cfg["meu_roteiro"]), 0.0
        else:
            frases, custo = provedores.gerar_roteiro(
                job["tema"], cfg.get("nicho_serie") or job["nicho"], n_frases,
                idioma=cfg.get("idioma") or "pt-BR",
                descricao_nicho=cfg.get("descricao_nicho") or "",
                roteiro_exemplo=cfg.get("roteiro_exemplo") or "",
                nome_serie=cfg.get("nome_serie") or "")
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
            arquivo, custo = provedores.gerar_voz(frase, voz, destino, idioma=cfg.get("idioma") or "pt-BR")
            custo_real += custo
            audios.append(arquivo)

        atualizar(job_id, etapa="montagem")
        musicas = cfg.get("musicas")
        if musicas is None:  # job antigo, sem config: trilha padrão de antes
            musicas = ["piano-de-terror"]
        video, duracao_video = pipeline.montar(
            frases, imagens, audios, voz, pasta, com_legenda=bool(job["legenda"]),
            opcoes={"musicas": musicas,
                    "musicas_nomes": [(catalogo.musica_por_id(m) or {}).get("nome", m)
                                      for m in musicas],
                    "volume_musica": cfg.get("volume_musica", 15),
                    "estilo_legenda": cfg.get("estilo_legenda") or "majestoso",
                    "glitch": cfg.get("glitch", False),
                    "idioma": cfg.get("idioma") or "pt-BR",
                    "abertura_animada": cfg.get("abertura_animada", False)})

        atualizar(job_id, status="pronto", etapa="pronto", video=video,
                  duracao_video=duracao_video, custo_real_brl=round(custo_real, 2), erro=None)
    except Exception as e:  # erro fica registrado, crédito volta, fila continua
        with TRAVA, banco() as con:
            atual = con.execute("SELECT usuario_id, credito_debitado, premium FROM jobs WHERE id=?",
                                (job_id,)).fetchone()
            if atual and atual["usuario_id"] and atual["credito_debitado"]:
                contas.estornar_credito(con, atual["usuario_id"])
                if atual["premium"]:
                    con.execute("UPDATE usuarios SET premium_usados=MAX(premium_usados-1,0)"
                                " WHERE id=?", (atual["usuario_id"],))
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
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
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
            if caminho == "/zernio":
                return self.ver_zernio()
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
            if caminho == "/series":
                usuario = self.usuario_atual()
                if exigir_login() and not usuario:
                    raise contas.ErroConta("faça login para continuar", 401)
                with banco() as con:
                    if usuario:
                        linhas = con.execute(
                            "SELECT * FROM series WHERE usuario_id=? ORDER BY atualizado_em DESC",
                            (usuario["id"],)).fetchall()
                    else:
                        linhas = con.execute(
                            "SELECT * FROM series ORDER BY atualizado_em DESC LIMIT 50").fetchall()
                return self.responder(200, {"series": [serie_publica(dict(l)) for l in linhas]})
            partes = caminho.split("/")
            if len(partes) == 3 and partes[1] == "series":
                with banco() as con:
                    linha = con.execute("SELECT * FROM series WHERE id=?",
                                        (partes[2],)).fetchone()
                if not linha:
                    return self.responder(404, {"erro": "série não encontrada"})
                serie = dict(linha)
                usuario = self.usuario_atual()
                if exigir_login() and (not usuario or serie.get("usuario_id") != usuario["id"]):
                    return self.responder(404, {"erro": "série não encontrada"})
                return self.responder(200, serie_publica(serie))
            if len(partes) == 3 and partes[1] == "jobs":
                job = buscar(partes[2])
                if not job or not self.pode_ver(job, self.usuario_atual()):
                    return self.responder(404, {"erro": "job não encontrado"})
                return self.responder(200, job_publico(job))
            if len(partes) == 4 and partes[1] == "jobs" and partes[3] == "video":
                job = buscar(partes[2])
                chave = self.path.partition("?k=")[2]
                link_ok = bool(job) and hmac.compare_digest(
                    chave.encode(), assinar_video(job["id"]).encode())
                if not job or not (link_ok or self.pode_ver(job, self.usuario_atual())):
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
            if caminho == "/zernio":
                return self.ligar_zernio()
            if caminho == "/zernio/desconectar":
                return self.desligar_zernio()
            partes = caminho.split("/")
            if len(partes) == 4 and partes[1] == "jobs" and partes[3] == "agendar":
                return self.agendar_job(partes[2])
            if caminho == "/webhooks/asaas":
                return self.webhook_asaas()
            if caminho == "/jobs":
                return self.criar_job()
            if caminho == "/series":
                return self.criar_serie()
            return self.responder(404, {"erro": "rota não encontrada"})
        except contas.ErroConta as e:
            return self.responder(e.codigo, {"erro": str(e)})

    def do_PUT(self):
        caminho = self.path.split("?")[0].rstrip("/") or "/"
        try:
            partes = caminho.split("/")
            if len(partes) == 3 and partes[1] == "series":
                dados = self.ler_json()
                usuario = self.usuario_atual()
                if exigir_login() and not usuario:
                    raise contas.ErroConta("faça login para continuar", 401)
                with TRAVA, banco() as con:
                    linha = con.execute("SELECT * FROM series WHERE id=?",
                                        (partes[2],)).fetchone()
                    if not linha:
                        return self.responder(404, {"erro": "série não encontrada"})
                    serie = dict(linha)
                    if exigir_login() and serie.get("usuario_id") != usuario["id"]:
                        return self.responder(404, {"erro": "série não encontrada"})
                    base = json.loads(serie["config_json"]) if serie["config_json"] else {}
                    cfg = validar_config_serie(dados, base)
                    nome = cfg.get("nome_serie") or serie["nome"]
                    con.execute(
                        "UPDATE series SET nome=?, config_json=?, atualizado_em=? WHERE id=?",
                        (nome, json.dumps(cfg, ensure_ascii=False), time.time(), partes[2]))
                    linha = con.execute("SELECT * FROM series WHERE id=?",
                                        (partes[2],)).fetchone()
                return self.responder(200, serie_publica(dict(linha)))
            return self.responder(404, {"erro": "rota não encontrada"})
        except contas.ErroConta as e:
            return self.responder(e.codigo, {"erro": str(e)})

    def criar_serie(self):
        dados = self.ler_json()
        usuario = self.usuario_atual()
        if exigir_login() and not usuario:
            raise contas.ErroConta("faça login para criar série", 401)
        cfg = validar_config_serie(dados)
        nome = cfg.get("nome_serie") or "Minha série"
        serie_id = uuid.uuid4().hex[:12]
        agora = time.time()
        with TRAVA, banco() as con:
            con.execute(
                "INSERT INTO series (id, usuario_id, nome, config_json, criado_em, atualizado_em)"
                " VALUES (?,?,?,?,?,?)",
                (serie_id, usuario["id"] if usuario else None, nome,
                 json.dumps(cfg, ensure_ascii=False), agora, agora))
            linha = con.execute("SELECT * FROM series WHERE id=?", (serie_id,)).fetchone()
        return self.responder(201, serie_publica(dict(linha)))

    def criar_job(self):
        dados = self.ler_json()
        usuario = self.usuario_atual()
        if exigir_login() and not usuario:
            raise contas.ErroConta("faça login para gerar vídeo", 401)

        # configuração da série: inline no job ou vinda de serie_id salvo
        cfg = {}
        if dados.get("serie_id"):
            with banco() as con:
                linha = con.execute("SELECT * FROM series WHERE id=?",
                                    (str(dados["serie_id"]),)).fetchone()
            if not linha:
                raise contas.ErroConta("série não encontrada", 404)
            serie = dict(linha)
            if exigir_login() and (not usuario or serie.get("usuario_id") != usuario["id"]):
                raise contas.ErroConta("série não encontrada", 404)
            cfg = json.loads(serie["config_json"]) if serie["config_json"] else {}
        cfg = validar_config_serie(dados, cfg)

        tema = str(dados.get("tema", "")).strip()
        nicho = str(dados.get("nicho") or cfg.get("nicho_serie") or "terror").strip()
        voz_id = str(dados.get("voz") or cfg.get("voz") or "rafael").strip()
        estilo_id = str(dados.get("estilo") or cfg.get("estilo") or "terror-ilustrado").strip()
        faixa = next((d for d in catalogo.DURACOES_SERIE
                      if d["id"] == cfg.get("duracao_faixa")), None)
        try:
            duracao = int(dados.get("duracao") or (faixa["segundos"] if faixa else 35))
        except (TypeError, ValueError):
            raise contas.ErroConta("duracao deve ser número de segundos") from None
        legenda = 1 if dados.get("legenda", cfg.get("legenda", True)) else 0
        cfg.setdefault("idioma", "pt-BR")
        cfg.setdefault("musicas", ["piano-de-terror"])
        cfg.setdefault("volume_musica", 15)
        cfg.setdefault("estilo_legenda", "majestoso")

        cfg.pop("meu_roteiro", None)
        meu_roteiro = str(dados.get("meu_roteiro") or "").strip()
        if meu_roteiro:
            plano_atual = usuario.get("plano") if usuario else None
            maximo = 600 if plano_atual == "cinema" else 1000
            if len(meu_roteiro) > maximo:
                raise contas.ErroConta(
                    f"o roteiro tem {len(meu_roteiro)} caracteres; o limite é {maximo}")
            if len(meu_roteiro) < 30:
                raise contas.ErroConta("roteiro curto demais: escreva pelo menos 30 caracteres")
            cfg["meu_roteiro"] = meu_roteiro
            tema = tema or " ".join(meu_roteiro.split())[:80]
        if not tema:
            raise contas.ErroConta("tema é obrigatório")
        if nicho not in catalogo.NICHOS and not catalogo.nicho_serie_por_id(nicho):
            raise contas.ErroConta(
                f"nicho inválido, use um de {catalogo.NICHOS} ou um nicho_serie do catálogo")
        if not catalogo.voz_por_id(voz_id):
            raise contas.ErroConta("voz inválida, veja GET /catalogo")
        if not catalogo.estilo_por_id(estilo_id):
            raise contas.ErroConta("estilo inválido, veja GET /catalogo")
        if not 15 <= duracao <= 90:
            raise contas.ErroConta("duracao entre 15 e 90 segundos")
        plano = planos.plano_por_id(usuario.get("plano")) if usuario else None
        limite = plano.get("duracao_max") if plano else None
        if limite and (duracao > limite or (faixa and faixa["segundos"] > limite)):
            raise contas.ErroConta(
                f"o plano {plano['nome']} gera vídeos de até {limite} segundos")

        # conta sem plano só tem crédito de teste (e-mails do dono): não limita
        usa_premium = bool(plano and (catalogo.voz_por_id(voz_id)["premium"]
                                      or catalogo.estilo_por_id(estilo_id)["premium"]))
        if usa_premium and not plano["premium"]:
            raise contas.ErroConta("os estilos realistas são do plano Pro", 403)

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
                " status, etapa, criado_em, atualizado_em, usuario_id, credito_debitado,"
                " config_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, tema, nicho, voz_id, estilo_id, duracao, legenda,
                 "na_fila", "na_fila", agora, agora,
                 usuario["id"] if usuario else None, debitado,
                 json.dumps(cfg, ensure_ascii=False)))
            if usa_premium:  # erro aqui desfaz também o débito do crédito
                cur = con.execute(
                    "UPDATE usuarios SET premium_usados=COALESCE(premium_usados,0)+1"
                    " WHERE id=? AND COALESCE(premium_usados,0)<?",
                    (usuario["id"], plano["premium"]))
                if cur.rowcount != 1:
                    raise contas.ErroConta(
                        f"você já usou os {plano['premium']} vídeos premium deste mês; "
                        "escolha um estilo comum", 403)
                con.execute("UPDATE jobs SET premium=1 WHERE id=?", (job_id,))
        return self.responder(201, job_publico(buscar(job_id)))

    # ----------------------------------------------------------- Asaas
    def criar_assinatura(self):
        usuario = self.usuario_obrigatorio()
        dados = self.ler_json()
        plano = planos.plano_por_id(dados.get("plano"))
        if not plano:
            raise contas.ErroConta(
                "plano inválido, use um de " + ", ".join(planos.PLANOS))
        if plano.get("em_breve"):
            raise contas.ErroConta(f"o plano {plano['nome']} ainda não está à venda", 409)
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
            if assinatura_id and usuario.get("plano_assinatura") == plano["id"] \
                    and status != "cancelada":
                assinatura = asaas.buscar_assinatura(assinatura_id)  # reusa a atual
                status = assinatura.get("status", status)
            else:
                antiga = assinatura_id if status != "cancelada" else None
                assinatura = asaas.criar_assinatura(cliente_id, plano, usuario["email"])
                assinatura_id = assinatura["id"]
                if antiga:  # troca de plano: não deixa duas cobranças
                    try:
                        asaas.cancelar_assinatura(antiga)
                    except asaas.ErroAsaas:
                        asaas.cancelar_assinatura(assinatura_id)
                        raise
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
                " plano_assinatura=?, assinatura_status=? WHERE id=?",
                (cliente_id, assinatura_id, plano["id"],
                 "ativa" if status_fatura in ("CONFIRMED", "RECEIVED") else "pendente",
                 usuario["id"]))
        return self.responder(201, {
            "plano": plano["id"], "plano_nome": plano["nome"],
            "preco_brl": plano["preco_brl"], "creditos": plano["creditos"],
            "assinatura_id": assinatura_id, "status": status,
            "status_fatura": status_fatura, "invoiceUrl": invoice_url,
        })

    # ----------------------------------------------------------- Zernio
    def ver_zernio(self):
        usuario = self.usuario_obrigatorio()
        saida = {"disponivel": zernio.disponivel(), "conectado": False, "contas": []}
        if saida["disponivel"] and usuario.get("zernio_chave"):
            saida["conectado"] = True
            try:
                saida["contas"] = zernio.contas(zernio.decifrar(usuario["zernio_chave"]))
            except zernio.ErroZernio as e:
                saida["aviso"] = str(e)
        return self.responder(200, saida)

    def ligar_zernio(self):
        usuario = self.usuario_obrigatorio()
        if not zernio.disponivel():
            return self.responder(503, {"erro": "agendamento ainda não ligado no servidor"})
        chave = str(self.ler_json().get("chave", "")).strip()
        if not chave or not chave.isascii() or any(c.isspace() for c in chave):
            raise contas.ErroConta("cole a chave da API do Zernio, sem espaços")
        try:
            lista = zernio.contas(chave)  # testa antes de guardar
        except zernio.ErroZernio as e:
            return self.responder(400, {"erro": str(e)})
        with TRAVA, banco() as con:
            con.execute("UPDATE usuarios SET zernio_chave=? WHERE id=?",
                        (zernio.cifrar(chave), usuario["id"]))
        return self.responder(200, {"disponivel": True, "conectado": True, "contas": lista})

    def desligar_zernio(self):
        usuario = self.usuario_obrigatorio()
        with TRAVA, banco() as con:
            con.execute("UPDATE usuarios SET zernio_chave=NULL WHERE id=?", (usuario["id"],))
        return self.responder(200, {"conectado": False})

    def agendar_job(self, job_id):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        usuario = self.usuario_obrigatorio()
        dados = self.ler_json()
        job = buscar(job_id)
        if not job or job.get("usuario_id") != usuario["id"]:
            return self.responder(404, {"erro": "vídeo não encontrado"})
        if job["status"] != "pronto" or not job["video"] or not os.path.exists(job["video"]):
            raise contas.ErroConta("este vídeo não está mais disponível no servidor")
        if not zernio.disponivel() or not usuario.get("zernio_chave"):
            raise contas.ErroConta("conecte seu Zernio em Minha conta")
        fuso = ZoneInfo("America/Sao_Paulo")
        try:
            quando = datetime.strptime(str(dados.get("quando")), "%Y-%m-%dT%H:%M")
        except ValueError:
            raise contas.ErroConta("escolha o dia e a hora") from None
        if quando.replace(tzinfo=fuso) <= datetime.now(fuso):
            raise contas.ErroConta("escolha um horário no futuro")
        legenda = str(dados.get("legenda", "")).strip()[:2000]
        titulo = str(dados.get("titulo") or job["tema"]).strip()[:100]
        tiktok = dados.get("tiktok") or {}
        try:
            chave = zernio.decifrar(usuario["zernio_chave"])
            ids = set(dados.get("contas") or [])
            escolhidas = [c for c in zernio.contas(chave) if c["id"] in ids]
            if not escolhidas:
                raise contas.ErroConta("marque pelo menos uma rede")
            if any(c["rede"] == "tiktok" for c in escolhidas) and not (
                    tiktok.get("aceito") is True and tiktok.get("privacidade")):
                raise contas.ErroConta("no TikTok, escolha quem pode ver e marque o aceite")
            with TRAVA, banco() as con:  # reserva: clique duplo não agenda duas vezes
                livre = con.execute(
                    "UPDATE jobs SET agendado_para=? WHERE id=? AND agendado_para IS NULL",
                    (str(dados["quando"]), job_id)).rowcount == 1
            if not livre:
                raise contas.ErroConta("este vídeo já foi agendado", 409)
            try:
                url = zernio.enviar_video(chave, job["video"])
                zernio.agendar(chave, url, str(dados["quando"]) + ":00", legenda, titulo,
                               escolhidas, tiktok, f"{job_id}-{dados['quando']}")
            except Exception:
                atualizar(job_id, agendado_para=None)
                raise
        except zernio.ErroZernio as e:
            return self.responder(502, {"erro": str(e)})
        return self.responder(201, {"agendado_para": str(dados["quando"])})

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
        if not esperado or self.headers.get("asaas-access-token", "") != esperado:
            return self.responder(401, {"erro": "token do webhook inválido"})
        dados = self.ler_json()
        evento = str(dados.get("event", ""))
        with TRAVA, banco() as con:
            if evento in ("PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"):
                pagamento = dados.get("payment") or {}
                usuario = self._usuario_do_evento(con, pagamento)
                if not usuario:
                    return self.responder(200, {"ok": True, "ignorado": "usuário não achado"})
                # vale o que foi pago, não o último botão clicado
                plano = planos.plano_por_valor(pagamento.get("value")) \
                    or planos.plano_por_id(usuario.get("plano"))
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
                # aviso da assinatura antiga (troca de plano) não cancela a nova
                if usuario and assinatura.get("id") in (None, usuario.get("asaas_subscription_id")):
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
