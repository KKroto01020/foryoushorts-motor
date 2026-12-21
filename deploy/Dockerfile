# ForYouShorts — motor (Python + ffmpeg + Pillow)
#
# ATENÇÃO ao contexto de build: este Dockerfile espera ser construído a
# partir da pasta autoshortz-clone/ (a que contém motor/ e deploy/), assim:
#
#   docker build -f deploy/Dockerfile -t foryoushorts-motor .
#
# No Render, o render.yaml já aponta o contexto e o caminho certos.

FROM python:3.12-slim

# ffmpeg monta o vídeo; o resto é limpeza para a imagem ficar leve.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Pillow desenha as legendas e trata as imagens.
RUN pip install --no-cache-dir pillow cryptography

WORKDIR /app

# Só o motor entra na imagem. A página (site/) é hospedada separada.
COPY motor/*.py ./
COPY motor/musicas ./musicas

# Roda sem ser root, por segurança.
RUN useradd --create-home motor && chown -R motor:motor /app
USER motor

# A hospedagem manda a porta pela variável PORT (Render, Oracle etc.).
# Sem PORT definida, o padrão local é 8765.
ENV PORT=8765
EXPOSE 8765

# O motor responde em /saude quando está de pé.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8765')+'/saude', timeout=4)"

CMD ["python", "app.py"]
