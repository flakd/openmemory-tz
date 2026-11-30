# mem0/openmemory-mcp with configurable memory timestamps.
# Same app, same config; only mem0's hardcoded US/Pacific is replaced.
ARG BASE_IMAGE=mem0/openmemory-mcp:latest
FROM ${BASE_IMAGE}

LABEL org.opencontainers.image.title="openmemory-mcp-tz" \
      org.opencontainers.image.description="OpenMemory MCP with memory timestamps in MEM0_TIMEZONE / TZ instead of US/Pacific" \
      org.opencontainers.image.source="https://github.com/flakd/openmemory-tz" \
      org.opencontainers.image.licenses="Apache-2.0"

COPY patch_tz.py /tmp/patch_tz.py
# Fails the build if the base image no longer has the expected code.
RUN python /tmp/patch_tz.py \
    && find "$(python -c 'import mem0,os;print(os.path.dirname(mem0.__file__))')" -name '*.pyc' -delete \
    && rm /tmp/patch_tz.py
COPY patch_openmemory.py /tmp/patch_openmemory.py
# Fails the build if the base image no longer has the expected code.
RUN python /tmp/patch_openmemory.py \
    && rm /tmp/patch_openmemory.py
