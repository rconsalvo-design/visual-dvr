FROM postgis/postgis:15-3.4

# Install pgvector from apt (easier than building from source)
RUN apt-get update && apt-get install -y \
    postgresql-15-pgvector \
    && rm -rf /var/lib/apt/lists/*
