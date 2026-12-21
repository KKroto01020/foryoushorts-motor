"""Catálogo inicial: 12 vozes e 12 estilos (de vozes-e-estilos.md).

Cada voz já sabe qual provedor pago vai usar quando as chaves chegarem.
Hoje, sem chave, todas caem na voz local (TTS da máquina) só para testar
o fluxo; a velocidade e o tom (pitch) de cada uma já são aplicados.
"""

# Vozes da tela "Configurações da série" (prints do Márcio, 20/12/2026).
# Rafael/Heitor/Vicente usam ids Fish públicos já pesquisados na noite de
# 20/12 (Horror Narrator / NARRADOR MASCULINO / Deep Calm Narrator).
# Bianca/Clara: vozes brasileiras oficiais e licenciadas da Fish Audio
# ("Letícia" e "Juliana").
VOZES_SERIE = [
    {"id": "rafael", "nome": "Rafael", "genero": "masculina", "serie": True,
     "perfil": "grave, suspense (Horror Narrator)", "nicho": "terror, suspense",
     "provedor": "fish", "modelo": "s3-pro-free",
     "voz_api": "b1b4f30bc0f04d1ea366f0c209a0ed5f",
     "custo_900_chars_brl": 0.08, "velocidade": 92, "pitch": 0.94, "pausa_s": 0.8,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "heitor", "nome": "Heitor", "genero": "masculina", "serie": True,
     "perfil": "masculina comum, narrador profissional", "nicho": "histórias, fatos",
     "provedor": "fish", "modelo": "s3-pro-free",
     "voz_api": "1144e96e33694aae97cee8860f367897",
     "custo_900_chars_brl": 0.08, "velocidade": 100, "pitch": 1.0, "pausa_s": 0.6,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "vicente", "nome": "Vicente", "genero": "masculina", "serie": True,
     "perfil": "velha/sábia, calma e profunda (Deep Calm Narrator)", "nicho": "mitologia, história, lições de vida",
     "provedor": "fish", "modelo": "s3-pro-free",
     "voz_api": "319010b746ea48fe8137531bb52caa49",
     "custo_900_chars_brl": 0.08, "velocidade": 90, "pitch": 0.92, "pausa_s": 0.9,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "bianca", "nome": "Bianca", "genero": "feminina", "serie": True,
     "perfil": "feminina suave", "nicho": "histórias, lições de vida",
     "provedor": "fish", "modelo": "s3-pro-free", "voz_api": "b3c060cc41544a7da94a2c487647c902",
     "custo_900_chars_brl": 0.08, "velocidade": 94, "pitch": 0.98, "pausa_s": 0.7,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "clara", "nome": "Clara", "genero": "feminina", "serie": True,
     "perfil": "feminina clara, limpa", "nicho": "fatos, histórias infantis",
     "provedor": "fish", "modelo": "s3-pro-free", "voz_api": "1fc4379203314257aaedbb7c6ab565bb",
     "custo_900_chars_brl": 0.08, "velocidade": 100, "pitch": 1.02, "pausa_s": 0.5,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
]

VOZES = VOZES_SERIE + [
    {"id": "narrador-sombrio", "nome": "Narrador Sombrio", "genero": "masculina",
     "perfil": "grave, lento, pausas longas", "nicho": "terror, mistério",
     "provedor": "elevenlabs", "modelo": "eleven_v3", "voz_api": "",  # preencher com o voice_id desenhado
     "custo_900_chars_brl": 0.41, "velocidade": 88, "pitch": 0.94, "pausa_s": 0.9,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "sussurro-feminino", "nome": "Sussurro Feminino", "genero": "feminina",
     "perfil": "sussurrada, tensa", "nicho": "terror, creepypasta",
     "provedor": "elevenlabs", "modelo": "eleven_v3", "voz_api": "",
     "custo_900_chars_brl": 0.41, "velocidade": 90, "pitch": 0.97, "pausa_s": 0.9,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "voz-do-alem", "nome": "Voz do Além", "genero": "masculina",
     "perfil": "rouco, maduro", "nicho": "lenda urbana, sobrenatural",
     "provedor": "fish", "modelo": "drama-3", "voz_api": "",
     "custo_900_chars_brl": 0.26, "velocidade": 92, "pitch": 0.93, "pausa_s": 0.8,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "narradora-meia-noite", "nome": "Narradora da Meia-Noite", "genero": "feminina",
     "perfil": "madura, calma e fria", "nicho": "true crime, mistério",
     "provedor": "fish", "modelo": "drama-3", "voz_api": "",
     "custo_900_chars_brl": 0.26, "velocidade": 94, "pitch": 0.98, "pausa_s": 0.8,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "contador-de-historias", "nome": "Contador de Histórias", "genero": "masculina",
     "perfil": "quente, ritmo de fogueira", "nicho": "histórias, curiosidades",
     "provedor": "inworld", "modelo": "tts-2", "voz_api": "",
     "custo_900_chars_brl": 0.13, "velocidade": 100, "pitch": 1.0, "pausa_s": 0.6,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "narradora-jovem", "nome": "Narradora Jovem", "genero": "feminina",
     "perfil": "jovem, energia de TikTok", "nicho": "fofoca, fatos, curiosidades",
     "provedor": "inworld", "modelo": "tts-2", "voz_api": "",
     "custo_900_chars_brl": 0.13, "velocidade": 108, "pitch": 1.02, "pausa_s": 0.5,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "voz-de-documentario", "nome": "Voz de Documentário", "genero": "masculina",
     "perfil": "firme, autoridade", "nicho": "história, ciência, guerra",
     "provedor": "azure", "modelo": "neural-hd", "voz_api": "pt-BR-AntonioNeural",
     "custo_900_chars_brl": 0.11, "velocidade": 97, "pitch": 0.99, "pausa_s": 0.6,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "narradora-clara", "nome": "Narradora Clara", "genero": "feminina",
     "perfil": "limpa, didática", "nicho": "educação, finanças, saúde",
     "provedor": "azure", "modelo": "neural-hd", "voz_api": "pt-BR-FranciscaNeural",
     "custo_900_chars_brl": 0.11, "velocidade": 100, "pitch": 1.0, "pausa_s": 0.5,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "motivador", "nome": "Motivador", "genero": "masculina",
     "perfil": "forte, frases curtas, impacto", "nicho": "motivação, estoicismo",
     "provedor": "elevenlabs", "modelo": "eleven_turbo_v2_5", "voz_api": "",
     "custo_900_chars_brl": 0.21, "velocidade": 102, "pitch": 0.97, "pausa_s": 0.7,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "voz-suave", "nome": "Voz Suave", "genero": "feminina",
     "perfil": "suave, acolhedora", "nicho": "bem-estar, frases, fé",
     "provedor": "google", "modelo": "chirp-3-hd", "voz_api": "pt-BR-Chirp3-HD-Kore",
     "custo_900_chars_brl": 0.15, "velocidade": 96, "pitch": 1.0, "pausa_s": 0.6,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
    {"id": "locutor-de-noticias", "nome": "Locutor de Notícias", "genero": "masculina",
     "perfil": "rápido, direto", "nicho": "notícias, esporte, economia",
     "provedor": "fish", "modelo": "s2.1-pro", "voz_api": "",
     "custo_900_chars_brl": 0.08, "velocidade": 110, "pitch": 1.0, "pausa_s": 0.4,
     "voz_local": "avocado_v2:vdc_13210_pt_br_90f5a638"},
    {"id": "voz-da-vovo", "nome": "Voz da Vovó", "genero": "feminina",
     "perfil": "idosa, carinhosa", "nicho": "receitas, simpatia, histórias",
     "provedor": "elevenlabs", "modelo": "eleven_v3", "voz_api": "",
     "custo_900_chars_brl": 0.41, "velocidade": 92, "pitch": 1.0, "pausa_s": 0.7,
     "voz_local": "avocado_v2:vdc_6534_pt_br_5851170f"},
]

NEGATIVO = "text, watermark, logo, deformed hands, extra fingers, blurry, low quality"

ESTILOS = [
    {"id": "camera-de-seguranca", "nome": "Câmera de Segurança", "nicho": "terror, flagra, mistério",
     "modelo_fal": "fal-ai/flux-pro/kontext/text-to-image", "custo_imagem_brl": 0.22,
     "prompt_base": "grainy CCTV security camera footage, night vision green tint, wide angle, {cena}, photorealistic, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(8, 26, 18), (24, 68, 44), (140, 220, 170)]},
    {"id": "terror-realista", "nome": "Terror Realista", "nicho": "terror, creepypasta",
     "modelo_fal": "fal-ai/flux-pro/kontext/text-to-image", "custo_imagem_brl": 0.22,
     "prompt_base": "cinematic horror film still, dark moody lighting, fog, photorealistic, shallow depth of field, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(10, 8, 20), (38, 24, 58), (200, 180, 255)]},
    {"id": "foto-realista", "nome": "Foto Realista", "nicho": "fatos, história, true crime",
     "modelo_fal": "fal-ai/flux-pro/kontext/text-to-image", "custo_imagem_brl": 0.22,
     "prompt_base": "photorealistic photo, natural light, 85mm lens, detailed skin, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(24, 30, 44), (70, 92, 120), (240, 220, 190)]},
    {"id": "cinema-3d", "nome": "Cinema 3D", "nicho": "histórias, infantil, curiosidades",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "3D animated movie render, soft cinematic lighting, original characters, soft shadows, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(30, 44, 92), (96, 140, 220), (255, 210, 130)]},
    {"id": "anime-sombrio", "nome": "Anime Sombrio", "nicho": "terror anime, lendas",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "dark anime illustration, dramatic shadows, muted colors, detailed background, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(16, 14, 34), (64, 40, 92), (255, 120, 150)]},
    {"id": "ilustracao-de-livro", "nome": "Ilustração de Livro", "nicho": "histórias, fábulas, infantil",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "storybook illustration, painterly, warm colors, detailed, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(52, 36, 22), (140, 96, 52), (255, 224, 170)]},
    {"id": "quadrinhos", "nome": "Quadrinhos", "nicho": "heróis, história, humor",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "comic book panel art, bold ink outlines, halftone shading, dynamic angle, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(20, 20, 60), (200, 40, 50), (255, 220, 60)]},
    {"id": "desenho-animado", "nome": "Desenho animado", "nicho": "humor, educativo, infantil",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "2D cartoon, thick outlines, flat bright colors, simple background, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(40, 120, 200), (120, 210, 240), (255, 240, 160)]},
    {"id": "noir-preto-e-branco", "nome": "Noir Preto e Branco", "nicho": "crime, mistério, frases",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "black and white film noir, high contrast, venetian blind shadows, 1940s mood, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(8, 8, 8), (70, 70, 70), (240, 240, 240)]},
    {"id": "pintura-classica", "nome": "Pintura Clássica", "nicho": "filosofia, história, fé",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "classical oil painting, chiaroscuro lighting, museum quality, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(34, 24, 14), (110, 78, 40), (250, 225, 180)]},
    {"id": "game-3d", "nome": "Game 3D", "nicho": "games, humor, histórias",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "video game screenshot style, stylized 3D render, vibrant, third person view, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(14, 40, 60), (30, 160, 180), (180, 255, 220)]},
    {"id": "blocos-e-bonecos", "nome": "Blocos e Bonecos", "nicho": "humor, infantil, curiosidades",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "toy brick diorama, miniature plastic figures, tilt-shift photo, playful, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(60, 140, 60), (240, 190, 60), (255, 120, 90)]},
    {"id": "terror-ilustrado", "nome": "Terror ilustrado", "nicho": "terror, histórias assustadoras",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "dark illustrated horror storybook art, ink and watercolor, eerie lantern light, expressive scared character, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(12, 18, 34), (34, 52, 78), (255, 190, 90)]},
    {"id": "medieval", "nome": "Medieval", "nicho": "mitologia, história, figuras históricas",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "medieval illuminated manuscript inspired illustration, castle throne room, old king and guards, rich purple and gold, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(42, 28, 52), (96, 62, 110), (245, 205, 120)]},
    {"id": "pixel-art", "nome": "Pixel art", "nicho": "games, histórias, humor",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "retro pixel art scene, 16-bit game style, chunky pixels, night village with small house and pine trees, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(16, 20, 64), (44, 80, 140), (255, 170, 200)]},
    {"id": "xilogravura", "nome": "Xilogravura", "nicho": "história, lendas, terror clássico",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "black and white woodcut engraving, bold carved lines, old church and crows, high contrast print texture, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(18, 18, 18), (90, 90, 90), (245, 240, 230)]},
    {"id": "animacao-3d", "nome": "Animação 3D", "nicho": "histórias infantis, histórias",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "cute 3D animation render, soft clay-like character holding a lantern in a misty forest, warm glow, original character, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(20, 48, 58), (58, 120, 110), (255, 205, 130)]},
    {"id": "polaroid", "nome": "Polaroid", "nicho": "terror realista, crimes reais, mistério",
     "modelo_fal": "fal-ai/flux-pro/kontext/text-to-image", "custo_imagem_brl": 0.22,
     "prompt_base": "grainy instant polaroid photo, harsh flash in a dark room, found-photo horror mood, slightly tilted framing, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(30, 34, 30), (92, 104, 88), (240, 235, 210)]},
    {"id": "astrofotografia", "nome": "Astrofotografia", "nicho": "curiosidades, universo, motivação",
     "modelo_fal": "fal-ai/flux/schnell", "custo_imagem_brl": 0.03,
     "prompt_base": "deep space astrophotography, colorful nebula and stars, telescope photo, cosmic clouds in teal and magenta, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(6, 8, 28), (24, 70, 110), (255, 160, 220)]},
]

NICHOS = ["terror", "curiosidades", "historias", "motivacao", "fatos", "true-crime", "humor", "livre"]

# ---- telas "Configurações da série" (20/12/2026) ----
IDIOMAS = [
    {"id": "pt-BR", "nome": "Português (Brasil)", "tts_local": "pt_BR",
     "instrucao_roteiro": "português brasileiro"},
    {"id": "en-US", "nome": "Inglês (EUA)", "tts_local": "en_US",
     "instrucao_roteiro": "American English"},
    {"id": "es", "nome": "Espanhol", "tts_local": "es_ES",
     "instrucao_roteiro": "español neutro"},
]

DURACOES_SERIE = [
    {"id": "30-40", "nome": "30 a 40 segundos", "segundos": 35, "frases": 5},
    {"id": "60-70", "nome": "60 a 70 segundos", "segundos": 65, "frases": 9},
]

# nicho da série -> modelo de roteiro mock mais próximo
NICHOS_SERIE = [
    {"id": "historias-assustadoras", "nome": "Histórias assustadoras", "mock": "terror",
     "descricao_padrao": "Histórias de terror de arrepiar."},
    {"id": "historia", "nome": "História", "mock": "fatos", "descricao_padrao": ""},
    {"id": "mitologia-grega", "nome": "Mitologia grega", "mock": "historias", "descricao_padrao": ""},
    {"id": "figuras-historicas", "nome": "Figuras históricas", "mock": "fatos", "descricao_padrao": ""},
    {"id": "crimes-reais", "nome": "Crimes reais", "mock": "true-crime", "descricao_padrao": ""},
    {"id": "motivacao-estoica", "nome": "Motivação estoica", "mock": "motivacao", "descricao_padrao": ""},
    {"id": "licoes-de-vida", "nome": "Lições de vida", "mock": "motivacao", "descricao_padrao": ""},
    {"id": "historias-infantis", "nome": "Histórias infantis", "mock": "historias", "descricao_padrao": ""},
    {"id": "personalizado", "nome": "Personalizado", "mock": "livre", "descricao_padrao": ""},
]

# Músicas: trilhas procedurais geradas pelo motor (pipeline.py), sem
# copyright e sem arquivo externo. Crédito exibido no vídeo.
MUSICAS = [
    {"id": "melodia-sinistra", "nome": "Melodia sinistra", "descricao": "Assombrada e inquietante"},
    {"id": "piano-de-terror", "nome": "Piano de terror", "descricao": "Teclas escuras e arrepiantes"},
    {"id": "misterio-sem-solucao", "nome": "Mistério sem solução", "descricao": "Atmosfera de suspense e intriga"},
    {"id": "8-bit-lento", "nome": "8-bit lento", "descricao": "Chiptune sombrio com clima retrô"},
    {"id": "calmaria-antes-da-tempestade", "nome": "Calmaria antes da tempestade", "descricao": "Tensão crescente para revelações dramáticas"},
    {"id": "sinfonia-epica", "nome": "Sinfonia épica", "descricao": "Orquestral e majestosa para grandes histórias"},
]

ESTILOS_LEGENDA = [
    {"id": "traco-forte", "nome": "Traço forte"},
    {"id": "destaque-vermelho", "nome": "Destaque vermelho"},
    {"id": "suave", "nome": "Suave"},
    {"id": "karaoke", "nome": "Karaokê"},
    {"id": "majestoso", "nome": "Majestoso"},
    {"id": "fera", "nome": "Fera"},
    {"id": "elegante", "nome": "Elegante"},
    {"id": "pixel", "nome": "Pixel"},
]

EFEITOS = [
    {"id": "glitch", "nome": "Efeito glitch", "selo": "NOVO",
     "descricao": "Adiciona uma breve distorção de cor e um tremor na troca de cenas. Ideal para histórias de terror, suspense e crimes reais."},
    {"id": "abertura-animada", "nome": "Abertura animada", "selo": "PREMIUM",
     "descricao": "Transforma a primeira imagem em um vídeo de 5 segundos."},
]


def idioma_por_id(iid):
    return next((i for i in IDIOMAS if i["id"] == iid), None)


def nicho_serie_por_id(nid):
    return next((n for n in NICHOS_SERIE if n["id"] == nid), None)


def musica_por_id(mid):
    return next((m for m in MUSICAS if m["id"] == mid), None)


def legenda_por_id(lid):
    return next((l for l in ESTILOS_LEGENDA if l["id"] == lid), None)


# Vozes e estilos premium (os de custo maior): só Pro (cota mensal) e Cinema IA.
for _v in VOZES:
    _v["premium"] = _v.get("custo_900_chars_brl", 0) >= 0.26
for _e in ESTILOS:
    _e["premium"] = _e.get("custo_imagem_brl", 0) >= 0.2


def voz_por_id(vid):
    return next((v for v in VOZES if v["id"] == vid), None)


def estilo_por_id(eid):
    return next((e for e in ESTILOS if e["id"] == eid), None)


def catalogo_publico():
    """Catálogo para o site, sem detalhe interno de provedor local."""
    return {
        # tela da série: só as 5 vozes nomeadas; as 12 antigas seguem válidas
        "vozes": [{k: v[k] for k in ("id", "nome", "genero", "perfil", "nicho", "provedor")}
                  for v in VOZES_SERIE],
        "vozes_extras": [{k: v[k] for k in ("id", "nome", "genero", "perfil", "nicho", "provedor")}
                         for v in VOZES if not v.get("serie")],
        "estilos": [{**{k: e[k] for k in ("id", "nome", "nicho", "prompt_base")},
                     "amostra": f"estilos/{e['id']}.jpg", "premium": e["premium"]}
                    for e in ESTILOS],
        "nichos": NICHOS,
        "nichos_serie": NICHOS_SERIE,
        "idiomas": [{k: i[k] for k in ("id", "nome")} for i in IDIOMAS],
        "duracoes_serie": DURACOES_SERIE,
        "musicas": MUSICAS,
        "estilos_legenda": ESTILOS_LEGENDA,
        "efeitos": EFEITOS,
    }
