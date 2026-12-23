FROM node:22-slim AS build
WORKDIR /app
RUN npm install --global pnpm@12
COPY package.json pnpm-lock.yaml pnpm-workspace.yam[l] .npmr[c] ./
RUN pnpm install --frozen-lockfile
COPY . .
# Next.js fixes the address of the API at build time.
ARG JOBOS_API_URL=http://api:8000
ENV JOBOS_API_URL=$JOBOS_API_URL NEXT_TELEMETRY_DISABLED=1
RUN pnpm build

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000 NEXT_TELEMETRY_DISABLED=1
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/publi[c] ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
