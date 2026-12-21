"""Montagem do vídeo: imagem estática + zoom lento + narração + legenda.

Mesmo formato aprovado no exemplo v2: 1080x1920, H.264 Main, yuv420p,
faixa tv BT.709, AAC 48 kHz estéreo, faststart.
"""
import os
import subprocess

import provedores
import math
import struct
import textwrap
import wave


def duracao(arquivo):
    saida = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", arquivo], text=True)
    return float(saida.strip())


def _ts(t):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


# Estilos de legenda das telas (20/12/2026). Cores ASS em &HAABBGGRR.
_ESTILOS_LEGENDA = {
    # id: (fonte, tamanho, primaria, secundaria, contorno, fundo, bold, italic, borderstyle, outline, shadow, spacing, angle, maiusculas)
    "traco-forte": ("DejaVu Sans", 64, "&H00FFFFFF", "&H000000FF", "&H00000000", "&H96000000", -1, 0, 1, 9, 3, 0, 0, True),
    "destaque-vermelho": ("DejaVu Sans", 60, "&H00FFFFFF", "&H000000FF", "&H00000000", "&H96000000", -1, 0, 1, 6, 2, 0, 0, True),
    "suave": ("DejaVu Sans", 56, "&H00FFFFFF", "&H000000FF", "&H66000000", "&H66000000", 0, 0, 1, 2, 4, 1, 0, False),
    "karaoke": ("DejaVu Sans", 60, "&H00FFFFFF", "&H00B43D8B", "&H00000000", "&H008B3DFF", -1, 0, 3, 6, 0, 0, 0, True),
    "majestoso": ("DejaVu Serif", 58, "&H00FFFFFF", "&H000000FF", "&H0000C8FF", "&H96000000", -1, 0, 1, 5, 3, 2, 0, True),
    "fera": ("DejaVu Sans", 64, "&H00FFFFFF", "&H000000FF", "&H00000000", "&H96000000", -1, -1, 1, 8, 4, 0, -4, True),
    "elegante": ("DejaVu Serif", 54, "&H00F5EFE6", "&H000000FF", "&H66000000", "&H66000000", 0, 0, 1, 2, 2, 3, 0, True),
    "pixel": ("DejaVu Sans Mono", 50, "&H00FFFFFF", "&H000000FF", "&H00000000", "&H96000000", -1, 0, 1, 6, 0, 4, 0, True),
}


def _esc_ass(texto):
    return texto.replace("{", "(").replace("}", ")").replace("\\", "/")


def _legenda_ass(frases, segmentos, total, destino, com_legenda=True,
                 estilo_legenda="majestoso", credito="",
                 tempos=None, falas=None):
    cfg = _ESTILOS_LEGENDA.get(estilo_legenda, _ESTILOS_LEGENDA["majestoso"])
    (fonte, tam, prim, sec, cont, fundo, bold, ital, borda, outline,
     shadow, spacing, angle, maiusc) = cfg
    cabecalho = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{fonte},{tam},{prim},{sec},{cont},{fundo},{bold},{ital},0,0,100,100,{spacing},{angle},{borda},{outline},{shadow},2,60,60,430,1
Style: Cred,DejaVu Sans,30,&H00CCCCCC,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    linhas = [cabecalho]
    if com_legenda:
        t = 0.0
        for cena, (frase, seg) in enumerate(zip(frases, segmentos)):
            texto = _esc_ass(frase.upper() if maiusc else frase)
            fim = t + seg - 0.05
            palavras = texto.split()
            # quebra só o texto visível (as marcas de cor/tempo não contam) e,
            # se não couber em 4 linhas, continua na "página" seguinte
            largura = max(14, int(940 / (tam * 0.68 + spacing)))
            linhas_txt = [l.split() for l in textwrap.wrap(texto, width=largura)]
            paginas = [linhas_txt[k:k + 4] for k in range(0, len(linhas_txt), 4)]
            # (início, fim) de cada palavra dentro da cena: o que foi ouvido no
            # áudio ou, sem isso, estimado pelo tamanho, só enquanto há voz
            marcas = tempos[cena] if tempos else None
            if not marcas or len(marcas) != len(palavras):
                voz_dur = falas[cena] if falas else seg
                pesos = [max(2, len(p)) for p in palavras]
                passo = voz_dur / max(1, sum(pesos))
                marcas, c = [], 0.0
                for peso in pesos:
                    marcas.append((c, c + peso * passo))
                    c += peso * passo
            inicios = [min(fim, t + m[0]) for m in marcas]
            n_pal = 0
            for pagina in paginas:
                qtd = sum(len(l) for l in pagina)
                p_ini = t + 0.02 if n_pal == 0 else inicios[n_pal]
                prox = n_pal + qtd
                p_fim = inicios[prox] if prox < len(palavras) else fim
                # limites de cada palavra da página, na tela
                lim = [max(p_ini, x) for x in inicios[n_pal:prox]] + [p_fim]
                n_pal = prox

                def montar_pagina(marca):
                    k, saida = 0, []
                    for l in pagina:
                        saida.append(" ".join(marca(k + x, p) for x, p in enumerate(l)))
                        k += len(l)
                    return r"\N".join(saida)

                def evento(a, b, corpo):
                    linhas.append(f"Dialogue: 0,{_ts(a)},{_ts(b)},Cap,,0,0,0,,{corpo}\n")

                if estilo_legenda == "karaoke":  # acende palavra a palavra (\k em centissegundos)
                    cs = [round((x - p_ini) * 100) for x in lim]
                    espera = r"{\k%d}" % cs[0] if cs[0] > 0 else ""
                    evento(p_ini, p_fim, espera + montar_pagina(
                        lambda k, p: r"{\k%d}%s" % (cs[k + 1] - cs[k], p)))
                elif estilo_legenda == "destaque-vermelho":  # palavra falada fica vermelha
                    if lim[0] > p_ini:
                        evento(p_ini, lim[0], montar_pagina(lambda k, p: p))
                    for i in range(qtd):
                        evento(lim[i], lim[i + 1], montar_pagina(
                            lambda k, p: r"{\c&H0000FF&}" + p + r"{\c&H00FFFFFF&}" if k == i else p))
                else:
                    evento(p_ini, p_fim, montar_pagina(lambda k, p: p))
            t += seg
    if credito:
        linhas.append(
            f"Dialogue: 0,{_ts(max(0, total - 3.5))},{_ts(total)},Cred,,0,0,0,,"
            f"{_esc_ass(credito)}\n")
    with open(destino, "w", encoding="utf-8") as f:
        f.writelines(linhas)
    return destino


# Músicas de fundo das telas: trilhas procedurais geradas aqui (sem
# copyright, sem arquivo externo). Cada nome = padrão de notas/onda.
# nota = frequência Hz; (freq, duração_relativa, ganho)
_TRILHAS = {
    "melodia-sinistra": ("sine", [(220.0, 2, .5), (207.65, 2, .5), (196.0, 2, .45),
                                  (185.0, 3, .5), (220.0, 2, .4), (164.81, 4, .5)]),
    "piano-de-terror": ("piano", [(110.0, 1, .8), (110.0, 1, .7), (116.54, 1, .8),
                                  (110.0, 2, .7), (98.0, 1, .8), (103.83, 1, .7),
                                  (110.0, 3, .8)]),
    "misterio-sem-solucao": ("sine", [(261.63, 2, .4), (246.94, 2, .4), (233.08, 2, .4),
                                      (220.0, 4, .45), (207.65, 2, .35), (196.0, 4, .4)]),
    "8-bit-lento": ("square", [(220.0, 1, .35), (261.63, 1, .35), (311.13, 1, .35),
                               (261.63, 1, .3), (196.0, 1, .35), (220.0, 2, .35)]),
    "calmaria-antes-da-tempestade": ("sine", [(196.0, 3, .35), (246.94, 3, .35),
                                              (293.66, 3, .4), (246.94, 3, .35),
                                              (220.0, 4, .45)]),
    "sinfonia-epica": ("piano", [(130.81, 2, .7), (196.0, 2, .6), (261.63, 2, .65),
                                 (329.63, 2, .6), (392.0, 3, .7), (329.63, 2, .55),
                                 (261.63, 4, .65)]),
}
_TEMPO_NOTA = 0.55  # segundos por unidade de duração


def _amostra_trilha(musica_id, total, sr=48000):
    """Amostras float -1..1 da trilha, com drone grave por baixo."""
    onda, notas = _TRILHAS.get(musica_id, _TRILHAS["piano-de-terror"])
    n = int(total * sr)
    ciclo = sum(d for _, d, _ in notas) * _TEMPO_NOTA
    amostras = [0.0] * n
    for i in range(n):
        t = i / sr
        pos = t % ciclo
        cursor, freq, ganho, inicio = 0.0, notas[0][0], notas[0][2], 0.0
        for f, d, g in notas:
            if pos < cursor + d * _TEMPO_NOTA:
                freq, ganho, inicio = f, g, cursor
                break
            cursor += d * _TEMPO_NOTA
        local = pos - inicio
        fase = 2 * math.pi * freq * local
        if onda == "square":
            v = 0.6 if math.sin(fase) >= 0 else -0.6
            v += 0.25 * math.sin(fase * 2)
        elif onda == "piano":  # harmônicos com queda, imita tecla
            queda = math.exp(-2.2 * local)
            v = queda * (math.sin(fase) + 0.5 * math.sin(fase * 2)
                         + 0.25 * math.sin(fase * 3))
        else:
            v = math.sin(fase) + 0.3 * math.sin(fase * 2)
        drone = 0.35 * math.sin(2 * math.pi * 55 * t)
        tremolo = 0.85 + 0.15 * math.sin(2 * math.pi * 0.25 * t)
        amostras[i] = (v * ganho + drone) * tremolo * 0.55
    return amostras


_PASTA_MUSICAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "musicas")


def _trilha_arquivos(destino, total, arquivos):
    """Monta a trilha com os MP3 do acervo (os mesmos que o site toca no play):
    cada faixa em laço pelo seu trecho, com crossfade curto entre elas."""
    fade = 0.4
    trecho = total / len(arquivos)
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for k, arq in enumerate(arquivos):
        dur = trecho + (fade if k < len(arquivos) - 1 else 0.0)
        cmd += ["-stream_loop", "-1", "-t", f"{dur:.3f}", "-i", arq]
    filtros, atual = [], "[0:a]"
    for k in range(1, len(arquivos)):
        filtros.append(f"{atual}[{k}:a]acrossfade=d={min(fade, trecho / 2):.3f}[x{k}]")
        atual = f"[x{k}]"
    if filtros:
        cmd += ["-filter_complex", ";".join(filtros), "-map", atual]
    cmd += ["-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", destino]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    return destino


def _trilha_musicas(destino, total, musicas):
    """Gera a trilha: várias selecionadas tocam em sequência (trechos
    iguais com crossfade curto), como uma seleção do acervo."""
    sr = 48000
    if not musicas:
        return None
    arquivos = [os.path.join(_PASTA_MUSICAS, m + ".mp3") for m in musicas]
    if all(os.path.isfile(a) for a in arquivos):
        return _trilha_arquivos(destino, total, arquivos)
    if len(musicas) == 1:
        amostras = _amostra_trilha(musicas[0], total, sr)
    else:
        amostras = [0.0] * int(total * sr)
        trecho = total / len(musicas)
        fade = int(0.4 * sr)
        for k, mid in enumerate(musicas):
            parte = _amostra_trilha(mid, trecho + 0.4, sr)
            base = int(k * trecho * sr)
            for i, v in enumerate(parte):
                idx = base + i
                if idx >= len(amostras):
                    break
                ganho = 1.0
                if k and i < fade:
                    ganho = i / fade
                if k < len(musicas) - 1 and i > len(parte) - fade:
                    ganho = min(ganho, (len(parte) - i) / fade)
                amostras[idx] += v * ganho
    with wave.open(destino, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        quadros = b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767))
            for v in amostras)
        w.writeframes(quadros)
    return destino


def _ffmpeg(args):
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-filter_threads", "1", "-filter_complex_threads", "1",
           "-threads", "1"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-500:]}")


def montar(frases, imagens, audios, voz, pasta, com_legenda=True, opcoes=None):
    opcoes = opcoes or {}
    musicas = [m for m in (opcoes.get("musicas") or []) if m in _TRILHAS]
    volume_musica = max(0, min(100, int(opcoes.get("volume_musica", 15)))) / 100.0
    estilo_legenda = opcoes.get("estilo_legenda") or "majestoso"
    glitch = bool(opcoes.get("glitch"))
    # Abertura animada (PREMIUM): SIMULAÇÃO sem IA de vídeo paga — zoom/pan
    # bem mais forte nos 5 primeiros segundos da primeira cena. Trocar por
    # provedor de vídeo pago quando houver (ver STATUS.md).
    abertura = bool(opcoes.get("abertura_animada"))
    """Junta tudo e devolve (mp4, duração_segundos)."""
    pausa = voz.get("pausa_s", 0.7)
    falas = [duracao(a) for a in audios]
    segmentos = [d + pausa for d in falas]
    total = sum(segmentos)
    n = len(frases)

    credito = ""
    if musicas and volume_musica > 0:
        nomes = ", ".join(opcoes.get("musicas_nomes") or musicas)
        credito = f"Trilha: {nomes} (acervo ForYouShorts)"
    ass = _legenda_ass(frases, segmentos, total, os.path.join(pasta, "legendas.ass"),
                       com_legenda, estilo_legenda=estilo_legenda, credito=credito,
                       falas=falas, tempos=[
                           provedores.tempos_das_palavras(a, f, d, opcoes.get("idioma", "pt-BR"))
                           for a, f, d in zip(audios, frases, falas)] if com_legenda else None)
    trilha = _trilha_musicas(os.path.join(pasta, "trilha.wav"), total, musicas) \
        if musicas and volume_musica > 0 else None

    # Memória: o Render grátis derruba o motor acima de 512 MB. Por isso cada
    # cena vira um arquivo à parte (uma imagem por vez) e só depois elas são
    # juntadas, sempre com poucas threads.
    lista = os.path.join(pasta, "cenas.txt")
    entradas, filtros = [], []
    cenas = []
    for aud in audios:
        entradas += ["-i", aud]
    if trilha:
        entradas += ["-i", trilha]

    pitch = voz.get("pitch", 1.0)
    for i in range(n):
        quadros = int(segmentos[i] * 30)
        if abertura and i == 0:
            # 5s de movimento forte (simulação do premium), depois assenta
            zoom = "if(lt(on,150),min(1+0.0028*on,1.42),1.42)"
            pan_x = "iw/2-(iw/zoom/2)+if(lt(on,150),-40+on*0.55,42)"
        else:
            zoom = "min(1+0.0011*on,1.09)"
            pan_x = "iw/2-(iw/zoom/2)"
        if glitch and i > 0:
            # tremor nos primeiros quadros da cena (troca de cena)
            pan_x += "+if(lt(on,6),if(eq(mod(on,2),0),14,-14),0)"
        filtro = (
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='{zoom}':d={quadros}"
            f":x='{pan_x}':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1")
        if glitch and i > 0:
            filtro += ",rgbashift=rh=10:bh=-10:enable='lt(t,0.2)'"
        cena = os.path.join(pasta, f"trecho{i + 1}.mp4")
        _ffmpeg(["-i", imagens[i], "-vf", filtro + ",format=yuv420p",
                 "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14",
                 "-threads", "2", cena])
        cenas.append(cena)
        filtros.append(
            f"[{i}:a]aresample=48000,rubberband=pitch={pitch},"
            f"apad=whole_dur={segmentos[i]:.3f},atrim=0:{segmentos[i]:.3f}[a{i}]")
    with open(lista, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(c)}'\n" for c in cenas)
    filtros.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[voz]")
    if trilha:
        filtros.append(
            f"[{n}:a]atrim=0:{total:.3f},volume={volume_musica:.3f},"
            f"afade=t=out:st={max(0, total - 2):.2f}:d=2[trilha]")
        filtros.append(
            "[voz][trilha]amix=inputs=2:duration=first:dropout_transition=0,"
            "loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    else:  # sem música: só a voz
        filtros.append("[voz]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    saida = os.path.join(pasta, "video.mp4")
    mixado = os.path.join(pasta, "som.wav")
    _ffmpeg(entradas + ["-filter_complex", ";".join(filtros), "-map", "[aout]",
                        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", mixado])
    _ffmpeg([
        "-f", "concat", "-safe", "0", "-i", lista, "-i", mixado,
        "-vf", f"ass={ass},setparams=range=tv:color_primaries=bt709"
               ":color_trc=bt709:colorspace=bt709,format=yuv420p",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "superfast", "-crf", "20",
        "-profile:v", "main", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        "-threads", "2", "-x264-params", "rc-lookahead=10:ref=2",
        "-movflags", "+faststart", saida])
    for c in cenas + [mixado]:
        os.remove(c)
    return saida, round(duracao(saida), 1)
