#!/bin/bash
set -a
source .env
set +a

docker stack deploy -c docker-compose.yml bodeganube
docker service ls