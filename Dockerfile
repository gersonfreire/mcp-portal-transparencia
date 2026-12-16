FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
ENV MCP_TRANSPORT=http MCP_HOST=0.0.0.0 PORT=8000
EXPOSE 8000
# A chave entra como variável de ambiente no deploy: PORTAL_TRANSPARENCIA_API_KEY
CMD ["mcp-portal-transparencia"]
