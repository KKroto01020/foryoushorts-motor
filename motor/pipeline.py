"""Montagem do vídeo: imagem estática + zoom lento + narração + legenda.

Mesmo formato aprovado no exemplo v2: 1080x1920, H.264 Main, yuv420p,
faixa tv BT.709, AAC 48 kHz estéreo, faststart.
"""
import os
import subprocess
import textwrap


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


def _legenda_ass(frases, segmentos, total, destino, com_legenda=True):
    cabecalho = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,430,1
Style: Cred,DejaVu Sans,30,&H00CCCCCC,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    linhas = [cabecalho]
    if com_legenda:
        t = 0.0
        for frase, seg in zip(frases, segmentos):
            texto = "\\N".join(textwrap.wrap(frase, width=26)[:4])
            linhas.append(f"Dialogue: 0,{_ts(t + 0.15)},{_ts(t + seg - 0.1)},Cap,,0,0,0,,{texto}\n")
            t += seg
    linhas.append(
        f"Dialogue: 0,{_ts(max(0, total - 3.5))},{_ts(total)},Cred,,0,0,0,,"
        "Trilha: ambiente gerado pelo motor\n")
    with open(destino, "w", encoding="utf-8") as f:
        f.writelines(linhas)
    return destino


def _trilha_ambiente(destino, total):
    """Drone tenso gerado na máquina (sem direito autoral): grave + ruído filtrado."""
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"sine=frequency=55:duration={total:.2f}",
           "-f", "lavfi", "-i", f"anoisesrc=color=brown:duration={total:.2f}:amplitude=0.5",
           "-filter_complex",
           "[0:a]volume=0.5[a];[1:a]lowpass=f=220,volume=0.7[b];"
           "[a][b]amix=inputs=2:duration=first,aresample=48000[out]",
           "-map", "[out]", destino]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return destino


def montar(frases, imagens, audios, voz, pasta, com_legenda=True):
    """Junta tudo e devolve (mp4, duração_segundos)."""
    pausa = voz.get("pausa_s", 0.7)
    segmentos = [duracao(a) + pausa for a in audios]
    total = sum(segmentos)
    n = len(frases)

    ass = _legenda_ass(frases, segmentos, total, os.path.join(pasta, "legendas.ass"), com_legenda)
    trilha = _trilha_ambiente(os.path.join(pasta, "trilha.wav"), total)

    entradas, filtros = [], []
    for img in imagens:
        entradas += ["-i", img]
    for aud in audios:
        entradas += ["-i", aud]
    entradas += ["-i", trilha]

    pitch = voz.get("pitch", 1.0)
    for i in range(n):
        quadros = int(segmentos[i] * 30)
        filtros.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='min(1+0.0011*on,1.09)':d={quadros}"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,setsar=1[v{i}]")
        filtros.append(
            f"[{n + i}:a]aresample=48000,rubberband=pitch={pitch},"
            f"apad=whole_dur={segmentos[i]:.3f},atrim=0:{segmentos[i]:.3f}[a{i}]")
    filtros.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vc]")
    filtros.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[voz]")
    filtros.append(
        f"[vc]ass={ass},setparams=range=tv:color_primaries=bt709"
        ":color_trc=bt709:colorspace=bt709,format=yuv420p[vout]")
    virada = sum(segmentos[:-2]) if n > 2 else total / 2
    filtros.append(
        f"[{2 * n}:a]atrim=0:{total:.3f},"
        f"volume='if(lt(t,{virada:.2f}),0.10,0.20)':eval=frame,"
        f"afade=t=out:st={max(0, total - 2):.2f}:d=2[trilha]")
    filtros.append(
        "[voz][trilha]amix=inputs=2:duration=first:dropout_transition=0,"
        "volume=2.2,alimiter=limit=0.95[aout]")

    saida = os.path.join(pasta, "video.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error"] + entradas + [
        "-filter_complex", ";".join(filtros),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-profile:v", "main", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", saida]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-500:]}")
    return saida, round(duracao(saida), 1)
