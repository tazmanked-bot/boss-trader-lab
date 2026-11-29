# Trusted substitute only. The staged CLI/model are never executed or loaded.
set -eu
fail() { printf 'REFUSED %s\n' "$1" >&2; exit 2; }
net=$(/probe/readlink /proc/self/ns/net)
pid=$(/probe/readlink /proc/self/ns/pid)
[ "$net" != "$1" ] || fail NETWORK_NAMESPACE
[ "$pid" != "$2" ] || fail PID_NAMESPACE
[ "$#" -ge 4 ] || fail PROBE_ARGUMENTS
shift 2
while IFS= read -r line; do
 case "$line" in *:*) name=${line%%:*}; name=${name##* }; case "$name" in lo) :;; *) fail NON_LOOPBACK_INTERFACE;; esac;; esac
done < /proc/net/dev
for hidden in /home /root /etc/shadow /etc/ssh /run/user /sys/fs/cgroup; do
 [ ! -e "$hidden" ] || fail CREDENTIAL_OR_HOST_TREE
 done
# Parent pins every intended ro-file destination; inspect actual mount flags.
for destination do
 found=false
 while IFS=' ' read -r mount parent device root point options rest; do
  if [ "$point" = "$destination" ]; then
   case ",$options," in *,ro,*) found=true;; *) fail WRITABLE_INPUT_MOUNT;; esac
  fi
 done < /proc/self/mountinfo
 [ "$found" = true ] || fail MISSING_INPUT_MOUNT
 [ -f "$destination" ] && [ -r "$destination" ] || fail UNREADABLE_INPUT
 done
# No writes are attempted against original staged artifacts or model.
[ "$HOME" = /work/home ] && [ "$PATH" = /nonexistent ] || fail ENVIRONMENT
[ -z "${SSH_AUTH_SOCK+x}" ] && [ -z "${AWS_ACCESS_KEY_ID+x}" ] || fail CREDENTIAL_ENV
/probe/dash -c 'exit 0' & child=$!
wait "$child" || fail CHILD_REAP
printf 'RUNTIME_NAMESPACE_040_PASS\n'
