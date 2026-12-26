# Imagem base fixada por digest (alerta Pinned-Dependencies do OpenSSF
# Scorecard). Para atualizar: resolva o digest atual de python:3.12-slim no
# registro e troque o valor abaixo, conferindo a imagem depois.
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

LABEL org.opencontainers.image.title="mcp-portal-transparencia" \
      org.opencontainers.image.description="Servidor MCP para a API de Dados do Portal da Transparência" \
      org.opencontainers.image.source="https://github.com/gersonfreire/mcp-portal-transparencia" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
# Dependências fixadas por versão e hash em requirements.txt; o pacote roda
# direto do código-fonte copiado, sem instalação local fora da lista.
COPY requirements.txt ./
RUN pip install --no-cache-dir --require-hashes -r requirements.txt \
 && useradd --create-home --uid 10001 appuser
COPY src ./src
ENV PYTHONPATH=/app/src
USER appuser

# Modo padrão da imagem: HTTP na porta 8000. Para stdio, rode com
# -e MCP_TRANSPORT=stdio e -i (sem -p).
# No deploy HTTP, defina PORTAL_TRANSPARENCIA_API_KEY e MCP_SEGREDO_URL ou MCP_TOKEN.
# Sem um dos dois, o servidor não inicia, porque escuta em 0.0.0.0.
ENV MCP_TRANSPORT=http MCP_HOST=0.0.0.0 PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/health', timeout=4)"
CMD ["python", "-m", "portal_transparencia_mcp"]
