"""Provedores trocáveis por configuração (.env / variáveis de ambiente).

Sem chave: roteiro mock, imagem local, voz local. Custo R$ 0.
Provedores reais (só ligam com a chave no .env):
  ROTEIRO_PROVIDER=groq      + GROQ_API_KEY       (grátis, 100 pedidos/dia)
  IMAGEM_PROVIDER=fal        + FAL_KEY            (precisa de crédito, mín. US$ 10)
  VOZ_PROVIDER=fish          + FISH_API_KEY       (s3-pro-free no teste, s3-pro pago)
  VOZ_PROVIDER=elevenlabs    + ELEVENLABS_API_KEY (suspense; sem chave fica desligada)
  VOZ_PROVIDER=pago                               (usa o provedor de cada voz)
Erro de provedor vira ErroProvedor com mensagem curta, sem vazar chave.
Nunca gasta nada sozinho: quem chama decide ligar no .env.
"""
import json
import re
import uuid
import unicodedata
import difflib
import os
import random
import subprocess
import urllib.error
import urllib.request


class ErroProvedor(Exception):
    pass


def config(nome, padrao=""):
    return os.environ.get(nome, padrao).strip()


def _sem_chave(texto, *segredos):
    for segredo in segredos:
        if segredo:
            texto = texto.replace(segredo, "***")
    return texto


def _post(url, corpo, cabecalhos, nome, segredos=(), timeout=300):
    """POST JSON; devolve os bytes da resposta. Erro HTTP vira ErroProvedor."""
    # sem User-Agent próprio o Cloudflare barra o "Python-urllib" (erro 1010)
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(),
                                 headers={"User-Agent": "ForYouShorts", **cabecalhos})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        try:
            detalhe = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            detalhe = ""
        detalhe = _sem_chave(detalhe, *segredos).strip()
        erro = ErroProvedor(f"{nome} respondeu erro HTTP {e.code}"
                            + (f": {detalhe}" if detalhe else ""))
        erro.codigo_http = e.code
        erro.detalhe = detalhe
        raise erro from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ErroProvedor(f"não consegui falar com {nome}, tente de novo") from None


# ---------------------------------------------------------------- roteiro
# Mock: modelos de história por nicho, com gancho, escalada e virada.
# Serve para testar o motor e como reserva se a IA de texto cair.
_MODELOS = {
    "terror": [
        "Às três da manhã, a câmera pegou {tema}. E ele não se mexeu por duas horas.",
        "No começo, parecia só uma sombra parada. Mas a cada minuto, chegava um passo mais perto.",
        "Às três e quarenta e sete, levantou a cabeça. E olhou direto pra câmera.",
        "O detalhe que ninguém percebeu: atrás dele, a porta já estava aberta.",
        "Então ele sussurrou o nome de quem morava ali. Um nome que ele não tinha como saber.",
        "De manhã, não havia ninguém. Só pegadas molhadas, indo da rua até a janela do quarto.",
        "A polícia disse que era trote. Mas a câmera gravou de novo na noite seguinte.",
        "Dessa vez, ele não estava do lado de fora. Você abriria a porta?",
    ],
    "curiosidades": [
        "Você não vai acreditar no que descobriram sobre {tema}.",
        "Durante anos, todo mundo achou que era lenda. Até alguém filmar.",
        "O detalhe mais estranho é o tamanho: muito maior do que qualquer registro antigo.",
        "Cientistas tentaram explicar três vezes. Nas três, a explicação caiu.",
        "E o mais curioso: acontece sempre no mesmo horário, sem falhar um dia.",
        "Quem viu de perto conta a mesma coisa, palavra por palavra.",
        "Até hoje, ninguém sabe o motivo. Mas todo mundo volta pra ver de novo.",
        "Você já tinha ouvido falar disso? Comenta aí.",
    ],
    "motivacao": [
        "Ninguém vai te salvar. E essa é a melhor notícia da sua vida.",
        "Enquanto você espera o momento certo, {tema} continua passando.",
        "Disciplina é fazer o que precisa, mesmo sem vontade nenhuma.",
        "Um ano de constância vence dez anos de intensidade sem rumo.",
        "Pare de negociar com a sua preguiça. Ela sempre ganha.",
        "O desconforto de hoje é o preço da liberdade de amanhã.",
        "Comece pequeno, mas comece hoje. Amanhã é desculpa.",
        "Daqui a um ano, você vai desejar ter começado agora.",
    ],
    "historias": [
        "Era uma vez, numa cidade pequena, uma história sobre {tema} que ninguém esqueceu.",
        "Tudo começou numa tarde comum, daquelas que parecem iguais a todas as outras.",
        "Mas um detalhe mudou tudo: uma carta, sem remetente, deixada na porta.",
        "Dentro, só uma frase. E essa frase apontava para um lugar que não existia no mapa.",
        "Mesmo com medo, ele foi. Porque algumas perguntas não deixam a gente dormir.",
        "O que ele encontrou lá mudou a cidade para sempre.",
        "E até hoje, quem passa por aquele lugar sente o mesmo arrepio.",
        "Histórias assim não morrem. Elas só esperam alguém contar de novo.",
    ],
    "fatos": [
        "Fato que quase ninguém sabe sobre {tema}.",
        "Os registros mais antigos já falavam disso, há mais de cem anos.",
        "O número impressiona: é maior do que a maioria imagina.",
        "Especialistas confirmaram depois de anos de estudo e medição.",
        "E tem um detalhe que muda tudo o que você pensava saber.",
        "Na prática, isso afeta a vida de milhões de pessoas todo dia.",
        "Mesmo assim, quase ninguém comenta. É segredo de especialista.",
        "Agora você sabe. Compartilha com quem precisa saber também.",
    ],
}
_MODELOS["true-crime"] = _MODELOS["terror"]
_MODELOS["humor"] = _MODELOS["curiosidades"]
_MODELOS["livre"] = _MODELOS["historias"]


_MODELOS_IDIOMA = {
    "en-US": [
        "At three in the morning, the camera caught {tema}. And it did not move for two hours.",
        "At first, it looked like just a shadow standing still. But every minute, it came one step closer.",
        "At three forty-seven, it raised its head. And looked straight at the camera.",
        "The detail nobody noticed: behind it, the door was already open.",
        "Then it whispered the name of the person who lived there. A name it could not possibly know.",
        "By morning, there was no one there. Only wet footprints, from the street to the bedroom window.",
        "The police said it was a prank. But the camera recorded it again the next night.",
        "This time, it was not outside. Would you open the door?",
        "And the worst part: the recording has no sound at all. Not even breathing.",
        "Some houses keep secrets. This one decided to show them.",
    ],
    "es": [
        "A las tres de la mañana, la cámara captó {tema}. Y no se movió durante dos horas.",
        "Al principio parecía solo una sombra quieta. Pero cada minuto se acercaba un paso más.",
        "A las tres y cuarenta y siete, levantó la cabeza. Y miró directo a la cámara.",
        "El detalle que nadie notó: detrás de él, la puerta ya estaba abierta.",
        "Entonces susurró el nombre de quien vivía allí. Un nombre que no podía saber.",
        "Por la mañana no había nadie. Solo huellas mojadas, de la calle a la ventana del cuarto.",
        "La policía dijo que era una broma. Pero la cámara lo grabó de nuevo la noche siguiente.",
        "Esta vez no estaba afuera. ¿Abrirías la puerta?",
        "Y lo peor: la grabación no tiene sonido. Ni siquiera la respiración.",
        "Algunas casas guardan secretos. Esta decidió mostrarlos.",
    ],
}
_EXTRAS_PT = [
    "E o pior: a gravação não tem som nenhum. Nem a respiração.",
    "Algumas casas guardam segredos. Essa decidiu mostrar.",
]


def roteiro_mock(tema, nicho, n_frases, idioma="pt-BR"):
    # nicho da série (ex.: historias-assustadoras) cai no modelo próximo
    try:
        from catalogo import nicho_serie_por_id
        serie = nicho_serie_por_id(nicho)
        if serie:
            nicho = serie["mock"]
    except Exception:
        pass
    if idioma in _MODELOS_IDIOMA:
        modelo = _MODELOS_IDIOMA[idioma]
    else:
        modelo = _MODELOS.get(nicho, _MODELOS["historias"]) + _EXTRAS_PT
    tema_limpo = tema.strip().rstrip(".")
    frases = [f.format(tema=tema_limpo) for f in modelo]
    if n_frases <= len(frases):
        if n_frases == len(frases):
            return frases
        return frases[: n_frases - 1] + [frases[-1]]
    return frases + [frases[-2]] * (n_frases - len(frases))


def _prompt_roteiro(tema, nicho, n_frases, idioma="pt-BR",
                    descricao_nicho="", roteiro_exemplo="", nome_serie=""):
    try:
        from catalogo import idioma_por_id, nicho_serie_por_id
        lingua = (idioma_por_id(idioma) or {}).get("instrucao_roteiro", "português brasileiro")
        serie = nicho_serie_por_id(nicho)
        nicho_nome = serie["nome"] if serie else nicho
    except Exception:
        lingua, nicho_nome = "português brasileiro", nicho
    partes = [
        f"Escreva um roteiro de Short em {lingua} sobre: {tema}.",
        f"Nicho: {nicho_nome}.",
    ]
    if nome_serie:
        partes.append(f"Nome da série: {nome_serie}.")
    if descricao_nicho:
        partes.append(f"Descrição do nicho dada pelo criador: {descricao_nicho}")
    if roteiro_exemplo:
        partes.append("Imite o estilo de narração deste roteiro de exemplo "
                      f"(sem copiar o conteúdo): {roteiro_exemplo[:1200]}")
    partes.append(
        "Regras: conte uma única história ou ideia, do começo ao fim, em que cada frase "
        "leva à próxima. A primeira frase é o gancho: no máximo 12 palavras, com uma "
        "situação concreta que dá vontade de saber o resto. Use detalhes específicos "
        "(um lugar, um objeto, um horário) e mantenha os mesmos personagens. Aumente a "
        "tensão ou a curiosidade a cada frase. A penúltima ou a última frase responde ao "
        "gancho com uma virada que faz sentido. Frases faladas, simples, com no máximo "
        "18 palavras. Evite clichês e frases vagas. Se o assunto for real (curiosidades, "
        "história, ciência), não invente fatos, nomes, datas ou números.")
    partes.append(
        f"Responda só com o roteiro: exatamente {n_frases} frases, uma por linha, sem "
        "numeração, sem título, sem emoji e sem explicação. Termine com a virada ou com "
        "uma pergunta curta que puxa comentário. Cada frase deve poder virar uma imagem.")
    return " ".join(partes)


def frases_do_roteiro(texto, maximo=100):
    """Roteiro do próprio cliente: divide em cenas sem mudar nenhuma palavra."""
    texto = re.sub(r"[{}\\]", " ", texto)  # marcas que a legenda leria como comando
    pedacos = []
    for linha in texto.splitlines():
        for frase in re.split(r"(?<=[.!?…])\s+", " ".join(linha.split())):
            while len(frase) > maximo:  # frase longa: corta na vírgula ou no espaço
                corte = max(frase.rfind(p, 0, maximo) + 1 for p in (",", ";", ":"))
                if corte < maximo // 2:
                    corte = frase.rfind(" ", 0, maximo + 1)
                if corte <= 0:
                    corte = maximo
                pedacos.append(frase[:corte].strip())
                frase = frase[corte:].strip()
            if frase:
                pedacos.append(frase)
    frases = []
    for p in pedacos:  # junta frases curtinhas para não criar cena demais
        if frases and len(frases[-1]) + 1 + len(p) <= maximo:
            frases[-1] += " " + p
        else:
            frases.append(p)
    return frases


def _frases_do_texto(texto, n_frases, nome):
    frases = [l.strip(" -0123456789.") for l in texto.splitlines() if l.strip()]
    if len(frases) < 3:
        raise ErroProvedor(f"{nome} devolveu roteiro curto demais, tente de novo")
    return frases[:n_frases]


def roteiro_groq(tema, nicho, n_frases, **opcoes):
    """Groq grátis (openai/gpt-oss-120b, 100 pedidos/dia). Custo R$ 0."""
    chave = config("GROQ_API_KEY")
    if not chave:
        raise ErroProvedor("roteiro Groq desligado: falta GROQ_API_KEY no .env")
    base = config("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    modelo = config("GROQ_MODEL", "openai/gpt-oss-120b")
    try:
        resposta = _post(
            f"{base}/chat/completions",
            {"model": modelo,
             "messages": [{"role": "user",
                           "content": _prompt_roteiro(tema, nicho, n_frases, **opcoes)}],
             "temperature": 0.8},
            {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
            "Groq", segredos=(chave,), timeout=120)
    except ErroProvedor as e:
        if getattr(e, "codigo_http", None) == 429:
            raise ErroProvedor(
                "Groq: limite grátis atingido por agora, tente mais tarde") from None
        raise
    dados = json.loads(resposta)
    return _frases_do_texto(dados["choices"][0]["message"]["content"], n_frases, "Groq")


def roteiro_llm(tema, nicho, n_frases, **opcoes):
    """IA de texto genérica via API compatível com OpenAI (reserva)."""
    chave = config("LLM_API_KEY")
    if not chave:
        raise ErroProvedor("ROTEIRO_PROVIDER=llm mas LLM_API_KEY está vazia no .env")
    base = config("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    modelo = config("LLM_MODEL", "gpt-4o-mini")
    resposta = _post(
        f"{base}/chat/completions",
        {"model": modelo,
         "messages": [{"role": "user",
                       "content": _prompt_roteiro(tema, nicho, n_frases)}],
         "temperature": 0.8},
        {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        "LLM", segredos=(chave,), timeout=120)
    dados = json.loads(resposta)
    return _frases_do_texto(dados["choices"][0]["message"]["content"], n_frases, "LLM")


def gerar_roteiro(tema, nicho, n_frases, idioma="pt-BR", descricao_nicho="",
                  roteiro_exemplo="", nome_serie=""):
    opcoes = dict(idioma=idioma, descricao_nicho=descricao_nicho,
                  roteiro_exemplo=roteiro_exemplo, nome_serie=nome_serie)
    provedor = config("ROTEIRO_PROVIDER", "mock").lower()
    if provedor == "mock":
        return roteiro_mock(tema, nicho, n_frases, idioma=idioma), 0.0
    if provedor == "groq":
        return roteiro_groq(tema, nicho, n_frases, **opcoes), 0.0  # grátis
    if provedor == "llm":
        return roteiro_llm(tema, nicho, n_frases, **opcoes), 0.02  # centavos, ver plano.md
    raise ErroProvedor(f"ROTEIRO_PROVIDER desconhecido: {provedor} (use mock, groq ou llm)")


# ----------------------------------------------------------------- imagem
def imagem_local(cena, estilo, indice, destino):
    """Imagem de teste gerada na máquina (PIL): céu, lua, silhueta, grão.

    Não é a arte final — é para o motor rodar de ponta a ponta sem chave.
    A paleta muda por estilo e a cena varia por índice.
    """
    from PIL import Image, ImageDraw, ImageFilter

    W, H = 1080, 1920
    topo, meio, luz = estilo["paleta"]
    rng = random.Random(hash((cena, indice)) & 0xFFFFFFFF)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / H
        if t < 0.6:
            k = t / 0.6
            cor = tuple(int(topo[i] + (meio[i] - topo[i]) * k) for i in range(3))
        else:
            k = (t - 0.6) / 0.4
            cor = tuple(int(meio[i] * (1 - k * 0.75)) for i in range(3))
        for x in range(0, W, 4):
            for dx in range(4):
                px[x + dx, y] = cor
    d = ImageDraw.Draw(img, "RGBA")
    # lua / foco de luz, muda de lugar por cena
    mx, my, mr = 240 + (indice * 137) % 600, 300 + (indice * 61) % 260, 95
    d.ellipse([mx - mr * 2, my - mr * 2, mx + mr * 2, my + mr * 2], fill=luz + (36,))
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=luz + (235,))
    # prédios/casas em silhueta
    base = int(H * 0.78)
    x = -40
    while x < W:
        larg = rng.randint(150, 300)
        alt = rng.randint(260, 620)
        tom = tuple(max(0, int(c * 0.35)) for c in meio)
        d.rectangle([x, base - alt, x + larg, base], fill=tom + (255,))
        d.polygon([(x - 12, base - alt), (x + larg // 2, base - alt - 90),
                   (x + larg + 12, base - alt)], fill=tom + (255,))
        for _ in range(rng.randint(1, 5)):  # janelas acesas
            wx = x + rng.randint(24, max(25, larg - 54))
            wy = base - alt + rng.randint(50, max(51, alt - 80))
            d.rectangle([wx, wy, wx + 30, wy + 42], fill=(255, 214, 130, 230))
        x += larg + rng.randint(6, 40)
    # figura parada (silhueta) — muda de posição por cena
    fx = 300 + (indice * 173) % 480
    fy = base
    d.ellipse([fx - 34, fy - 300, fx + 34, fy - 232], fill=(5, 5, 8, 255))
    d.polygon([(fx - 52, fy), (fx - 26, fy - 240), (fx + 26, fy - 240), (fx + 52, fy)],
              fill=(5, 5, 8, 255))
    d.rectangle([0, base, W, H], fill=(4, 4, 6, 255))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    # grão de câmera
    ruido = Image.effect_noise((W, H), 22).convert("L")
    img = Image.blend(img, Image.merge("RGB", (ruido, ruido, ruido)), 0.08)
    # acabamento por estilo (imagem local de teste; arte real vem do fal)
    eid = estilo.get("id", "")
    if eid == "pixel-art":
        img = img.resize((135, 240), Image.NEAREST).resize((W, H), Image.NEAREST)
    elif eid in ("xilogravura", "noir-preto-e-branco"):
        img = img.convert("L").point(lambda v: 235 if v > 110 else 25).convert("RGB")
    elif eid == "polaroid":
        moldura = Image.new("RGB", (W, H), (242, 240, 235))
        foto = img.resize((940, 1500))
        moldura.paste(foto, (70, 90))
        img = moldura
    elif eid == "astrofotografia":
        d2 = ImageDraw.Draw(img, "RGBA")
        for _ in range(500):
            sx, sy = rng.randint(0, W), rng.randint(0, H)
            r = rng.choice((1, 1, 2, 3))
            d2.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 255, 255, 220))
    elif eid == "quadrinhos":
        d2 = ImageDraw.Draw(img, "RGBA")
        for yy in range(0, H, 36):
            for xx in range(0, W, 36):
                d2.ellipse([xx, yy, xx + 7, yy + 7], fill=(0, 0, 0, 70))
    img.save(destino, quality=90)
    return destino


def imagem_fal(cena, estilo, indice, destino):
    """FLUX via fal.ai. Precisa de FAL_KEY e de crédito na conta fal.ai."""
    chave = config("FAL_KEY")
    if not chave:
        raise ErroProvedor("imagem desligada: falta FAL_KEY no .env")
    from catalogo import NEGATIVO
    modelo = config("FAL_IMAGE_MODEL", estilo["modelo_fal"])
    try:
        resposta = _post(
            f"https://fal.run/{modelo}",
            {"prompt": estilo["prompt_base"].format(cena=cena),
             "negative_prompt": NEGATIVO,
             "image_size": {"width": 1080, "height": 1920},
             "num_images": 1,
             "aspect_ratio": "9:16",  # modelos Kontext ignoram image_size
             "seed": 1000 + indice},
            {"Authorization": f"Key {chave}", "Content-Type": "application/json"},
            "fal.ai", segredos=(chave,), timeout=300)
    except ErroProvedor as e:
        detalhe = (getattr(e, "detalhe", "") or "").lower()
        if getattr(e, "codigo_http", None) == 402 or any(
                p in detalhe for p in ("credit", "balance", "insufficient", "payment")):
            raise ErroProvedor(
                "imagem desligada: falta crédito fal.ai (mínimo US$ 10)") from None
        raise
    dados = json.loads(resposta)
    url = dados["images"][0]["url"]
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            conteudo = r.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ErroProvedor("fal.ai gerou a imagem mas o download falhou") from None
    with open(destino, "wb") as f:
        f.write(conteudo)
    return destino


def gerar_imagem(cena, estilo, indice, destino):
    provedor = config("IMAGEM_PROVIDER", "local").lower()
    if provedor == "local":
        return imagem_local(cena, estilo, indice, destino), 0.0
    if provedor == "fal":
        return imagem_fal(cena, estilo, indice, destino), estilo["custo_imagem_brl"]
    raise ErroProvedor(f"IMAGEM_PROVIDER desconhecido: {provedor}")


# -------------------------------------------------------------------- voz
def voz_local(texto, voz, destino, idioma="pt-BR"):
    """TTS da máquina (mesmo usado nos exemplos). Sem custo."""
    binario = config("TTS_BIN", "/opt/hatch/bin/tts")
    if not os.path.exists(binario):
        raise ErroProvedor(
            f"TTS local não encontrado em {binario}. "
            "Defina TTS_BIN no .env ou ligue VOZ_PROVIDER=elevenlabs/fish com chave.")
    try:
        from catalogo import idioma_por_id
        lingua = (idioma_por_id(idioma) or {}).get("tts_local", "pt_BR")
    except Exception:
        lingua = "pt_BR"
    cmd = [binario, "speak", "--text", texto, "--voice", voz["voz_local"],
           "--language", lingua, "--speed", str(voz["velocidade"]),
           "--format", "mp3", "--output", destino]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not os.path.exists(destino):
        raise ErroProvedor(f"TTS local falhou: {(r.stderr or r.stdout)[:300]}")
    return destino


def voz_elevenlabs(texto, voz, destino):
    """ElevenLabs (suspense). Desligada sem ELEVENLABS_API_KEY."""
    chave = config("ELEVENLABS_API_KEY")
    if not chave:
        raise ErroProvedor("voz ElevenLabs desligada: falta ELEVENLABS_API_KEY no .env")
    if not voz.get("voz_api"):
        raise ErroProvedor(
            f"voz '{voz['nome']}' ainda sem voice_id do ElevenLabs no catalogo.py "
            "(desenhar a voz e preencher voz_api)")
    modelo = config("ELEVENLABS_MODEL", voz["modelo"])
    audio = _post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voz['voz_api']}"
        "?output_format=mp3_44100_128",
        {"text": texto, "model_id": modelo,
         "voice_settings": {"stability": 0.35, "similarity_boost": 0.8,
                            "speed": voz["velocidade"] / 100}},
        {"xi-api-key": chave, "Content-Type": "application/json"},
        "ElevenLabs", segredos=(chave,), timeout=300)
    with open(destino, "wb") as f:
        f.write(audio)
    return destino


def _limpa(palavra):
    sem = unicodedata.normalize("NFD", palavra.lower())
    return "".join(c for c in sem if c.isalnum() and not unicodedata.combining(c))


def alinhar_tempos(texto, ouvidas, fim_audio):
    """Casa as palavras do roteiro com as que a transcrição ouviu e devolve
    (início, fim) de cada palavra do roteiro. None se não deu para casar."""
    palavras = texto.split()
    a = [_limpa(p) for p in palavras]
    b = [_limpa(str(o.get("word", ""))) for o in ouvidas]
    tempos = [None] * len(palavras)
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n):
            tempos[i + k] = (float(ouvidas[j + k]["start"]), float(ouvidas[j + k]["end"]))
    if not palavras or sum(t is not None for t in tempos) < len(palavras) / 2:
        return None
    i = 0
    while i < len(tempos):  # preenche as não reconhecidas no vão entre as vizinhas
        if tempos[i] is not None:
            i += 1
            continue
        j = i
        while j < len(tempos) and tempos[j] is None:
            j += 1
        ini = tempos[i - 1][1] if i else 0.0
        fim = max(ini, tempos[j][0] if j < len(tempos) else fim_audio)
        pesos = [max(2, len(p)) for p in palavras[i:j]]
        passo = (fim - ini) / sum(pesos)
        for k, peso in enumerate(pesos):
            tempos[i + k] = (ini, ini + peso * passo)
            ini += peso * passo
        i = j
    return tempos


def tempos_das_palavras(arquivo, texto, duracao_audio, idioma="pt-BR"):
    """Ouve o áudio da cena (Whisper no Groq) para a legenda acompanhar a voz.
    Qualquer falha devolve None e a legenda usa o tempo estimado."""
    chave = config("GROQ_API_KEY")
    if not chave:
        return None
    try:
        with open(arquivo, "rb") as f:
            audio = f.read()
        marca = "----fys" + uuid.uuid4().hex
        campos = [("model", "whisper-large-v3-turbo"), ("language", idioma[:2]),
                  ("response_format", "verbose_json"),
                  ("timestamp_granularities[]", "word")]
        corpo = b"".join(
            f'--{marca}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
            for n, v in campos)
        corpo += (f'--{marca}\r\nContent-Disposition: form-data; name="file"; '
                  f'filename="cena.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode()
        corpo += audio + f"\r\n--{marca}--\r\n".encode()
        pedido = urllib.request.Request(
            "https://api.groq.com/openai/v1/audio/transcriptions", data=corpo,
            headers={"Authorization": f"Bearer {chave}", "User-Agent": "ForYouShorts",
                     "Content-Type": f"multipart/form-data; boundary={marca}"})
        with urllib.request.urlopen(pedido, timeout=60) as r:
            ouvidas = json.loads(r.read()).get("words") or []
        return alinhar_tempos(texto, ouvidas, duracao_audio)
    except Exception as e:  # legenda nunca pode derrubar o vídeo
        print("legenda sem transcrição:", str(e).replace(chave, "***")[:200], flush=True)
        return None


def modelo_fish():
    """s3-pro-free agora (teste grátis); s3-pro depois, quando pagar."""
    return config("FISH_MODEL", "s3-pro-free")


def voz_fish(texto, voz, destino):
    """Fish Audio. Sem reference_id usa a voz padrão do Fish (testado: gera mp3)."""
    chave = config("FISH_API_KEY")
    if not chave:
        raise ErroProvedor("voz Fish desligada: falta FISH_API_KEY no .env")
    corpo = {"text": texto, "format": "mp3",
             "prosody": {"speed": voz["velocidade"] / 100}}
    if voz.get("voz_api"):  # reference_id só quando a voz tiver um no catálogo
        corpo["reference_id"] = voz["voz_api"]
    audio = _post(
        "https://api.fish.audio/v1/tts", corpo,
        {"Authorization": f"Bearer {chave}", "Content-Type": "application/json",
         "model": modelo_fish()},
        "Fish Audio", segredos=(chave,), timeout=300)
    if not audio:
        raise ErroProvedor("Fish Audio devolveu áudio vazio, tente de novo")
    with open(destino, "wb") as f:
        f.write(audio)
    return destino


def gerar_voz(texto, voz, destino, idioma="pt-BR"):
    """Retorna (arquivo, custo_brl) conforme VOZ_PROVIDER no .env.

    local = TTS da máquina; fish/elevenlabs = todas as vozes nesse provedor;
    pago = provedor previsto para cada voz no catálogo.
    """
    provedor = config("VOZ_PROVIDER", "local").lower()
    if provedor == "local":
        return voz_local(texto, voz, destino, idioma=idioma), 0.0
    custo = voz["custo_900_chars_brl"] * len(texto) / 900
    if provedor == "fish":
        arquivo = voz_fish(texto, voz, destino)
        return arquivo, 0.0 if modelo_fish().endswith("-free") else custo
    if provedor == "elevenlabs":
        return voz_elevenlabs(texto, voz, destino), custo
    if provedor == "pago":
        if voz["provedor"] == "elevenlabs":
            return voz_elevenlabs(texto, voz, destino), custo
        if voz["provedor"] == "fish":
            arquivo = voz_fish(texto, voz, destino)
            return arquivo, 0.0 if modelo_fish().endswith("-free") else custo
        raise ErroProvedor(
            f"voz '{voz['nome']}' prevê provedor '{voz['provedor']}', ainda sem adaptador. "
            "Use VOZ_PROVIDER=fish ou local.")
    raise ErroProvedor(
        f"VOZ_PROVIDER desconhecido: {provedor} (use local, fish, elevenlabs ou pago)")


def custo_estimado(voz, estilo, n_frases, caracteres):
    """Quanto este job custaria com as APIs pagas ligadas (para margem)."""
    return round(
        0.02  # roteiro
        + estilo["custo_imagem_brl"] * n_frases
        + voz["custo_900_chars_brl"] * caracteres / 900
        + 0.05,  # render/storage
        2)


def estado_provedores():
    """Estado para GET /saude: só diz se a chave existe, nunca mostra a chave."""
    roteiro = config("ROTEIRO_PROVIDER", "mock").lower()
    imagem = config("IMAGEM_PROVIDER", "local").lower()
    voz = config("VOZ_PROVIDER", "local").lower()
    return {
        "roteiro": {
            "provedor": roteiro,
            "modelo": config("GROQ_MODEL", "openai/gpt-oss-120b") if roteiro == "groq" else None,
            "chave_configurada": bool(config("GROQ_API_KEY")) if roteiro == "groq"
            else bool(config("LLM_API_KEY")) if roteiro == "llm" else None,
            "custo": "grátis" if roteiro in ("mock", "groq") else "pago",
        },
        "imagem": {
            "provedor": imagem,
            "chave_configurada": bool(config("FAL_KEY")) if imagem == "fal" else None,
            "observacao": "precisa de crédito fal.ai (mínimo US$ 10)"
            if imagem == "fal" else "imagem gerada na máquina",
        },
        "voz": {
            "provedor": voz,
            "modelo_fish": modelo_fish(),
            "fish_configurada": bool(config("FISH_API_KEY")),
            "elevenlabs_configurada": bool(config("ELEVENLABS_API_KEY")),
        },
        "pagamento": {
            "provedor": "asaas",
            "chave_configurada": bool(config("ASAAS_API_KEY")),
            "observacao": "ligado" if config("ASAAS_API_KEY")
            else "desligado: falta conta Asaas",
        },
        "exigir_login": config("EXIGIR_LOGIN", "0") == "1",
    }
