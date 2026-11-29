FROM registry.home.lenninge.de/fischertechnik-base:latest

COPY src/ /app/src/

CMD ["python", "-m", "fischertechnik"]