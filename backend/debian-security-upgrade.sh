#!/bin/sh
set -eu

debian_sources=/etc/apt/sources.list.d/debian.sources
if [ -n "${DEBIAN_SNAPSHOT:-}" ]; then
    cp "$debian_sources" /tmp/debian.sources
    sed -i \
        -e "s|http://deb.debian.org/debian-security|http://snapshot.debian.org/archive/debian-security/$DEBIAN_SNAPSHOT|g" \
        -e "s|http://deb.debian.org/debian|http://snapshot.debian.org/archive/debian/$DEBIAN_SNAPSHOT|g" \
        "$debian_sources"
fi

apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends

if [ -n "${DEBIAN_SNAPSHOT:-}" ]; then
    mv /tmp/debian.sources "$debian_sources"
fi
rm -rf /var/lib/apt/lists/*
