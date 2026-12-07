#!/system/bin/sh
# Install through a root manager; recovery and hot activation are unsupported.
[ "$BOOTMODE" = true ] || abort "Install Power Diagnostics in the root manager app."
[ "$ARCH" = arm64 ] || abort "This package requires arm64 Android."
[ -f "$MODPATH/bin/powerdiag-recorder" ] || abort "Recorder binary is missing; use the CI module ZIP."
ui_print "- Local diagnostics only; no reboot or kernel settings are changed."
ui_print "- Logs: /data/adb/powerdiag (root-only)."
ui_print "- Limit: 8 boots; capture stops when full. Existing evidence is retained."
ui_print "- Hooks start at the next normal boot; this installer does not start them."
set_perm_recursive "$MODPATH" 0 0 0755 0644
for script in post-fs-data.sh service.sh boot-completed.sh late-load.sh collect.sh private-debugfs.sh action.sh; do
  set_perm "$MODPATH/$script" 0 0 0755
done
set_perm "$MODPATH/bin/powerdiag-recorder" 0 0 0755
