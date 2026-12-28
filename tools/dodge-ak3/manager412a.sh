# Fixed ARM64 BakaSU release. Query package metadata only, never invoke ksud.
manager412a() {
  pkg412=com.resukisu.resukisu
  daemon412=7535cd850f46aac2be6fa42323019077c463261244520488a19cdb4636d067b8
  same48 /data/adb/ksud "$daemon412"
  versions412=$(pm list packages --show-versioncode "$pkg412") || halt48 APP_QUERY
  printf '%s\n' "$versions412" | grep -Fxq "package:$pkg412 versionCode:35354" || halt48 APP_VERSION
  base412=$(pm path "$pkg412") || halt48 APP_QUERY
  printf '%s\n' "$base412" | awk '
    NR==1 && /^package:\/data\/app\/[^[:space:]]+\/base[.]apk$/ {ok=1}
    END {exit !(NR==1 && ok==1)}' || halt48 APP_LAYOUT
  apk412=${base412#package:}
  regular48 "$apk412" 11227592 738d8625a65ae5a907423805382615082015b0f361b368804944da1fdb2d0fe0
  regular48 "${apk412%/*}/lib/arm64/libksud.so" 6085435 "$daemon412"
}

# A permit, including a dangling link, left by either previous ZIP blocks this run.
no_legacy412a() {
  for old412 in /data/adb/ksu/dodge-354.allow /data/adb/ksu/dodge-354-r410.allow; do
    [ ! -e "$old412" ] && [ ! -L "$old412" ] || halt48 LEGACY_AUTH
  done
}
