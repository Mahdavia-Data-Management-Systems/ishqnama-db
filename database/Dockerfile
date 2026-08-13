FROM postgres:17

ENV POSTGRES_DB=ishqnama
ENV POSTGRES_USER=postgres

COPY scripts/seedData/ /docker-entrypoint-initdb.d/
