FROM node:26-alpine@sha256:6bd9ab43c0ec0190ca7b2d193906cb8b7edf6e7f4afa43ddeccd6452710bffb5 AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Fetch an exact Swagger UI distribution release into the build stage.
# npm verifies the registry tarball integrity and the version is not floating.
RUN npm pack --ignore-scripts --silent swagger-ui-dist@5.36.0 --pack-destination /tmp \
    && mkdir -p /tmp/swagger-ui \
    && tar -xzf /tmp/swagger-ui-dist-5.36.0.tgz -C /tmp/swagger-ui --strip-components=1

FROM nginx:1.31-alpine@sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae
# Keep Alpine security fixes current instead of inheriting stale packages
# from the upstream image snapshot.
RUN apk upgrade --no-cache
COPY --from=build /app/dist /usr/share/nginx/html
COPY --from=build /tmp/swagger-ui /usr/share/nginx/html/swagger-ui
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY docker-entrypoint.d/30-configure-trusted-proxies.sh /docker-entrypoint.d/30-configure-trusted-proxies.sh
RUN chmod 755 /docker-entrypoint.d/30-configure-trusted-proxies.sh \
    && touch /etc/nginx/trusted-proxies.conf
EXPOSE 80

