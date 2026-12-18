FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS rootfs
COPY build/pythoris /rootfs/usr/local/bin/pythoris
COPY LICENSE.txt /rootfs/usr/share/doc/pythoris/copyright
RUN set -eu; \
    files="/usr/bin/stty"; \
    for lib in $(for bin in /rootfs/usr/local/bin/pythoris /usr/bin/stty; do ldd "$bin"; done \
                 | grep -o '/[^ ]*' | sort -u); do \
      cp --parents -L "$lib" /rootfs; \
      files="$files $(readlink -f "$lib")"; \
    done; \
    cp --parents /usr/bin/stty /etc/ld.so.cache /rootfs; \
    for package in $(dpkg -S $files | cut -d: -f1 | sort -u); do \
      cp --parents "/usr/share/doc/$package/copyright" /rootfs; \
    done; \
    chroot --userspec=65532:65532 /rootfs /usr/local/bin/pythoris --version; \
    chroot --userspec=65532:65532 /rootfs /usr/bin/stty --version >/dev/null; \
    find /rootfs -type f | sort

FROM scratch
COPY --from=rootfs /rootfs /
ENV PATH=/usr/local/bin:/usr/bin
USER 65532:65532
ENTRYPOINT ["/usr/local/bin/pythoris"]
