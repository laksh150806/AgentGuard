FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
COPY src/agentguard ./src/agentguard
COPY web/monitor ./web/monitor
RUN chmod -R a+rX /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
USER 1000:1000
HEALTHCHECK --interval=10s --timeout=4s --start-period=3s CMD ["python","-c","import urllib.request; urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8765/ready',timeout=2)"]
CMD ["python","-m","agentguard.monitor","--require-existing","--db","/data/monitor.db","--tokens-file","/data/tokens.json"]
