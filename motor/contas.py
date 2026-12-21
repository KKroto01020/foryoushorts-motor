"""Contas, sessões e créditos (SQLite).

Senha guardada só como hash pbkdf2_hmac com salt. Token de sessão
guardado só como hash sha256; o token de verdade vai uma vez para o cliente.
1 crédito = 1 vídeo. Débito na criação do job, estorno se o job der erro.
"""
import hashlib
import hmac
import os
import secrets
import time

import planos

ITERACOES = 200_000
SESSAO_DIAS = 30


class ErroConta(Exception):
    def __init__(self, mensagem, codigo=400):
        super().__init__(mensagem)
        self.codigo = codigo


def criar_tabelas(con):
    con.execute("""CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL, senha_hash TEXT NOT NULL, nome TEXT,
        plano TEXT, creditos INTEGER NOT NULL DEFAULT 0,
        asaas_customer_id TEXT, asaas_subscription_id TEXT,
        assinatura_status TEXT DEFAULT '', criado_em REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS sessoes (
        token_hash TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL,
        criado_em REAL, expira_em REAL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS pagamentos (
        id TEXT PRIMARY KEY, usuario_id INTEGER, plano TEXT,
        valor REAL, status TEXT, criado_em REAL)""")


# ------------------------------------------------------------------ senha
def _hash_senha(senha, salt=None, iteracoes=ITERACOES):
    salt = salt or os.urandom(16)
    derivado = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, iteracoes)
    return f"pbkdf2${iteracoes}${salt.hex()}${derivado.hex()}"


def _senha_confere(senha, guardado):
    try:
        _, iteracoes, salt_hex, _ = guardado.split("$")
        calculado = _hash_senha(senha, bytes.fromhex(salt_hex), int(iteracoes))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calculado, guardado)


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def usuario_publico(u):
    if not u:
        return None
    plano = planos.plano_por_id(u.get("plano"))
    return {
        "id": u["id"], "nome": u["nome"], "email": u["email"],
        "plano": u.get("plano"),
        "plano_nome": plano["nome"] if plano else None,
        "creditos": u["creditos"],
        "assinatura_status": u.get("assinatura_status") or "",
        "criado_em": u.get("criado_em"),
    }


def _linha_usuario(con, onde, valor):
    linha = con.execute(f"SELECT * FROM usuarios WHERE {onde}=?", (valor,)).fetchone()
    return dict(linha) if linha else None


def usuario_por_id(con, usuario_id):
    return _linha_usuario(con, "id", usuario_id)


def usuario_por_email(con, email):
    return _linha_usuario(con, "email", str(email or "").strip().lower())


def _nova_sessao(con, usuario_id):
    token = secrets.token_urlsafe(32)
    agora = time.time()
    con.execute("INSERT INTO sessoes (token_hash, usuario_id, criado_em, expira_em)"
                " VALUES (?,?,?,?)",
                (_token_hash(token), usuario_id, agora, agora + SESSAO_DIAS * 86400))
    return token


def _credito_teste(email):
    """1 crédito de teste para os e-mails listados em CREDITO_TESTE_EMAILS."""
    lista = os.environ.get("CREDITO_TESTE_EMAILS", "").lower().split(",")
    return 1 if email in [e.strip() for e in lista] else 0


def cadastrar(con, nome, email, senha):
    nome = str(nome or "").strip()
    email = str(email or "").strip().lower()
    senha = str(senha or "")
    if not nome:
        raise ErroConta("nome é obrigatório")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ErroConta("e-mail inválido")
    if len(senha) < 6:
        raise ErroConta("senha precisa de pelo menos 6 caracteres")
    if usuario_por_email(con, email):
        raise ErroConta("já existe conta com este e-mail, faça login", 409)
    cur = con.execute(
        "INSERT INTO usuarios (email, senha_hash, nome, plano, creditos, criado_em)"
        " VALUES (?,?,?,NULL,?,?)",
        (email, _hash_senha(senha), nome, _credito_teste(email), time.time()))
    usuario = usuario_por_id(con, cur.lastrowid)
    return _nova_sessao(con, usuario["id"]), usuario


def login(con, email, senha):
    usuario = usuario_por_email(con, email)
    if not usuario or not _senha_confere(str(senha or ""), usuario["senha_hash"]):
        raise ErroConta("e-mail ou senha incorretos", 401)
    return _nova_sessao(con, usuario["id"]), usuario


def sair(con, token):
    if token:
        con.execute("DELETE FROM sessoes WHERE token_hash=?", (_token_hash(token),))


def usuario_por_token(con, token):
    if not token:
        return None
    linha = con.execute(
        "SELECT u.* FROM sessoes s JOIN usuarios u ON u.id=s.usuario_id"
        " WHERE s.token_hash=? AND s.expira_em>?", (_token_hash(token), time.time())
    ).fetchone()
    return dict(linha) if linha else None


# --------------------------------------------------------------- créditos
def debitar_credito(con, usuario_id):
    """Debita 1 crédito. Retorna False se não tinha crédito."""
    cur = con.execute(
        "UPDATE usuarios SET creditos=creditos-1 WHERE id=? AND creditos>=1",
        (usuario_id,))
    return cur.rowcount == 1


def estornar_credito(con, usuario_id):
    con.execute("UPDATE usuarios SET creditos=creditos+1 WHERE id=?", (usuario_id,))


def creditar_pagamento(con, pagamento_id, usuario, plano, valor, status):
    """Libera os créditos do plano uma vez só por pagamento (idempotente).

    Retorna True se creditou agora, False se este pagamento já tinha entrado.
    """
    existe = con.execute("SELECT id FROM pagamentos WHERE id=?",
                         (str(pagamento_id),)).fetchone()
    if existe:
        return False
    con.execute(
        "INSERT INTO pagamentos (id, usuario_id, plano, valor, status, criado_em)"
        " VALUES (?,?,?,?,?,?)",
        (str(pagamento_id), usuario["id"], plano["id"], valor, status, time.time()))
    con.execute(
        "UPDATE usuarios SET creditos=creditos+?, plano=?, assinatura_status='ativa',"
        " premium_usados=0"
        " WHERE id=?",
        (plano["creditos"], plano["id"], usuario["id"]))
    return True


def marcar_assinatura_cancelada(con, usuario):
    con.execute("UPDATE usuarios SET assinatura_status='cancelada' WHERE id=?",
                (usuario["id"],))
