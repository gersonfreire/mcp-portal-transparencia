FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
ENV MCP_TRANSPORT=http MCP_HOST=0.0.0.0 PORT=8000
EXPOSE 8000
# No deploy, defina PORTAL_TRANSPARENCIA_API_KEY e MCP_SEGREDO_URL ou MCP_TOKEN.
# Sem um dos dois, o servidor não inicia, porque escuta em 0.0.0.0.
CMD ["mcp-portal-transparencia"]
