#!/usr/bin/env bash
# One occupancy replica under a pilot job, with rendezvous.
#
# Placement is the pilot's business, so a replica does not know which
# node it or its peers land on until it runs. It publishes its own
# brain address into a shared directory, waits for the wave to publish
# theirs, and builds the peer list from what it reads. The caller
# cannot pass CATALOG_BRAIN_PEERS because the caller does not know it.
set -euo pipefail

: "${OCC_REPLICA:?replica index}"
: "${OCC_WAVE:?replicas that must rendezvous}"
: "${OCC_RENDEZVOUS:?shared rendezvous directory}"
: "${OCC_BIN:?search binary}"
: "${OCC_ARGS:?search arguments}"
: "${OCC_BRAIN_PORT_BASE:=45000}"

host=$(hostname -f 2>/dev/null || hostname)
port=$((OCC_BRAIN_PORT_BASE + OCC_REPLICA))
mkdir -p "$OCC_RENDEZVOUS"
# Written to a temporary name and moved, so a reader never sees a
# half-written line.
printf '%s=tcp://%s:%s\n' "$OCC_REPLICA" "$host" "$port" \
  >"$OCC_RENDEZVOUS/.$OCC_REPLICA.tmp"
mv -f "$OCC_RENDEZVOUS/.$OCC_REPLICA.tmp" "$OCC_RENDEZVOUS/$OCC_REPLICA"

# Wait for the wave. A brain that starts alone elects itself leader of
# a group that does not exist yet, so this barrier is correctness and
# not tidiness.
deadline=$((SECONDS + ${OCC_RENDEZVOUS_TIMEOUT:-600}))
while (( $(find "$OCC_RENDEZVOUS" -maxdepth 1 -name '[0-9]*' | wc -l) < OCC_WAVE )); do
  if (( SECONDS > deadline )); then
    have=$(find "$OCC_RENDEZVOUS" -maxdepth 1 -name '[0-9]*' | wc -l)
    echo "rendezvous timed out with $have of $OCC_WAVE" >&2
    exit 1
  fi
  sleep 1
done

peers=
while IFS= read -r file; do
  entry=$(cat "$file")
  [[ ${entry%%=*} == "$OCC_REPLICA" ]] && continue
  peers="${peers:+$peers,}$entry"
done < <(find "$OCC_RENDEZVOUS" -maxdepth 1 -name '[0-9]*' | sort)

export CATALOG_REPLICA="$OCC_REPLICA"
export CATALOG_BRAIN_LISTEN="tcp://${host}:${port}"
export CATALOG_BRAIN_PEERS="$peers"
# One seed per replica. SEED_OFFSET is the campaign base; the replica
# index is the seed offset inside the wave.
export SEED_OFFSET=$(( ${SEED_OFFSET:-0} + OCC_REPLICA ))
echo "replica $OCC_REPLICA listening on ${host}:${port} seed ${SEED_OFFSET}"
# shellcheck disable=SC2086
exec "$OCC_BIN" $OCC_ARGS
