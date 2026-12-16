# The tests in a container, on any computer with Docker: Wine from WineHQ, a virtual screen, and
# stock AutoHotkey 2.0.31 (downloaded and checked by tools/get_autohotkey.py).
#
#   docker build -t proofreader-tests .
#   docker run --rm proofreader-tests                          # all tests
#   docker run --rm proofreader-tests python3 -m pytest -q -k select   # some of them
FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN dpkg --add-architecture i386 \
 && apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg xvfb xauth procps python3 python3-pytest \
 && mkdir -pm755 /etc/apt/keyrings \
 && curl -fsSL https://dl.winehq.org/wine-builds/winehq.key | gpg --dearmor -o /etc/apt/keyrings/winehq-archive.key \
 && curl -fsSL -o /etc/apt/sources.list.d/winehq-bookworm.sources https://dl.winehq.org/wine-builds/debian/dists/bookworm/winehq-bookworm.sources \
 && apt-get update \
 && apt-get install -y --install-recommends winehq-stable \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -m tester
USER tester
WORKDIR /home/tester/proofreader
ENV PSP_WINEPREFIX=/home/tester/.wine-proofreader \
    WINEPREFIX=/home/tester/.wine-proofreader \
    WINEARCH=win64 \
    WINEDEBUG=-all
COPY --chown=tester tools/get_autohotkey.py tools/
RUN python3 tools/get_autohotkey.py
COPY --chown=tester . .
# tools/docker_entry.sh makes the Wine prefix on the first run (no .NET or browser engine is needed).
ENTRYPOINT ["tools/docker_entry.sh"]
CMD ["python3", "-m", "pytest", "-q"]
