#!/usr/bin/env bash

IMAGENAME="ghcr.io/openconext/openconext-myconext/myconext-server"
VERSION=8.5.6

mvn clean install -DskipTests
docker build --tag ${IMAGENAME}:${VERSION} -f docker/Dockerfile .

# Push to registry
docker tag ${IMAGENAME}:${VERSION} $(hostname -f)/${IMAGENAME}:${VERSION}
docker push $(hostname -f)/${IMAGENAME}:${VERSION}
