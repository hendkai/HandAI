FROM debian:trixie-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends distcc ca-certificates \
    && mkdir -p /nix/store/7nbi22pcc92y2fqbkyp7h3srvvklmckb-glibc-2.40-224/lib \
    && ln -s /lib64/ld-linux-x86-64.so.2 \
        /nix/store/7nbi22pcc92y2fqbkyp7h3srvvklmckb-glibc-2.40-224/lib/ld-linux-x86-64.so.2 \
    && rm -rf /var/lib/apt/lists/*

ENV PATH="/home/hendrik/handai-build/buildroot/output/host/bin:${PATH}"

EXPOSE 3632

ENTRYPOINT ["distccd", "--no-detach", "--log-stderr", "--listen", "0.0.0.0", "--port", "3632"]
CMD ["--allow", "192.168.178.107/32", "--enable-tcp-insecure", "--jobs", "4"]
