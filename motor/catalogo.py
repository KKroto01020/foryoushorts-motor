"""Catálogo inicial: 12 vozes e 12 estilos (de vozes-e-estilos.md).

Cada voz já sabe qual provedor pago vai usar quando as chaves chegarem.
Hoje, sem chave, todas caem na voz local (TTS da máquina) só para testar
o fluxo; a velocidade e o tom (pitch) de cada uma já são aplicados.
"""

VOZES = [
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
     "modelo_fal": "fal-ai/flux-pro/kontext", "custo_imagem_brl": 0.06,
     "prompt_base": "grainy CCTV security camera footage, night vision green tint, wide angle, {cena}, photorealistic, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(8, 26, 18), (24, 68, 44), (140, 220, 170)]},
    {"id": "terror-realista", "nome": "Terror Realista", "nicho": "terror, creepypasta",
     "modelo_fal": "fal-ai/flux-pro/kontext", "custo_imagem_brl": 0.06,
     "prompt_base": "cinematic horror film still, dark moody lighting, fog, photorealistic, shallow depth of field, {cena}, vertical 9:16, subject centered, empty space at bottom for captions",
     "paleta": [(10, 8, 20), (38, 24, 58), (200, 180, 255)]},
    {"id": "foto-realista", "nome": "Foto Realista", "nicho": "fatos, história, true crime",
     "modelo_fal": "fal-ai/flux-pro/kontext", "custo_imagem_brl": 0.06,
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
    {"id": "desenho-animado", "nome": "Desenho Animado", "nicho": "humor, educativo, infantil",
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
]

NICHOS = ["terror", "curiosidades", "historias", "motivacao", "fatos", "true-crime", "humor", "livre"]


def voz_por_id(vid):
    return next((v for v in VOZES if v["id"] == vid), None)


def estilo_por_id(eid):
    return next((e for e in ESTILOS if e["id"] == eid), None)


def catalogo_publico():
    """Catálogo para o site, sem detalhe interno de provedor local."""
    return {
        "vozes": [{k: v[k] for k in ("id", "nome", "genero", "perfil", "nicho", "provedor")}
                  for v in VOZES],
        "estilos": [{k: e[k] for k in ("id", "nome", "nicho", "prompt_base")} for e in ESTILOS],
        "nichos": NICHOS,
    }
