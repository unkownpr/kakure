# Throwaway image for the bypass-mode experiment. Network is used ONLY at build time.
# Non-root user = the stock "node" user (uid 1000) of the base image.
FROM node:20-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends python3 procps >/dev/null \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g @anthropic-ai/claude-code@2.1.332 >/dev/null 2>&1
USER node
