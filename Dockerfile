FROM python:3.12-slim

LABEL org.opencontainers.image.title="mcp-portal-transparencia" \
      org.opencontainers.image.description="Servidor MCP para a API de Dados do Portal da Transparência" \
      org.opencontainers.image.source="https://github.com/gersonfreire/mcp-portal-transparencia" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . \
 && useradd --create-home --uid 10001 appuser
USER appuser

# Modo padrão da imagem: HTTP na porta 8000. Para stdio, rode com
# -e MCP_TRANSPORT=stdio e -i (sem -p).
# No deploy HTTP, defina PORTAL_TRANSPARENCIA_API_KEY e MCP_SEGREDO_URL ou MCP_TOKEN.
# Sem um dos dois, o servidor não inicia, porque escuta em 0.0.0.0.
ENV MCP_TRANSPORT=http MCP_HOST=0.0.0.0 PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/health', timeout=4)"
CMD ["mcp-portal-transparencia"]
