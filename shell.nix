{ pkgs ? import <nixpkgs> { } }:

pkgs.buildFHSEnv {
  name = "handai-buildroot-env";
  targetPkgs = pkgs: with pkgs; [
    gcc
    gnumake
    flex
    bison
    bc
    cpio
    unzip
    rsync
    wget
    file
    abootimg
    git
    openssl
    ncurses
    python3
    ccache
    distcc
    perl
    pkg-config
    which
    gawk
    gzip
    bzip2
    xz
    coreutils
    gnused
    gnugrep
    findutils
    diffutils
    patch
  ];
  runScript = "bash";
}
