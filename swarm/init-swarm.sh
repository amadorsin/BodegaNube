#!/bin/bash
# Uso: ./init-swarm.sh <IP_PRIVADA_MANAGER>
IP_MANAGER=$1

docker swarm init --advertise-addr "$IP_MANAGER"
echo "Ejecuta el comando 'docker swarm join' mostrado arriba en los nodos Worker."