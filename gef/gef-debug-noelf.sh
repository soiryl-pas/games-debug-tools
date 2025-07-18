#!/usr/bin/env bash
# This configuration assumes that ds-addons.py is already loaded, through a .gef.rc for example

# If the .nds hasn't yet been disassembled and compiled into a .elf file yet,
# a dummy ARM executable can be created for gef-remote to still work
# (and set the architecture correctly automatically)
# Also, commands and watchpoints do not work with this setup,
# this could either be due to melonDS's GDB stub, or qemu mode
dummyfile=$(mktemp)
echo "" | arm-none-eabi-as -o "$dummyfile"
arm-none-eabi-ld "$dummyfile" -o "$dummyfile".elf

# Toggle arm9 or arm7 for melonDS
export GDBPORT=3333
if [ "$1" = "7" ]; then
  export GDBPORT=3334
fi

# Config: INSERT ROMFILE HERE
romfile=""
configfile=$(mktemp)
cat <<EOF > "$configfile"
gef-remote --qemu-user localhost $GDBPORT

# Breakpoints
nb example-1 *0x02000200
nb example-2 *0x02011003

# Memory watches, loaded automatically in the context pane
#memory watch 0x2040000 0x40 byte

disable breakpoints
ctx
bls
EOF

# The window manager can reference this title for screen geometry configuration
melonDS \
  --qwindowtitle "melonDS gef-debug" \
  "$romfile" &
melonPID=$!

kitty \
  -o font_size=8 \
  -o confirm_os_window_close=0 \
  --start-as maximized \
  gef "$dummyfile" -x "$configfile"

# Only closing GEF is required for everything to close
kill -9 "$melonPID"
rm -f "$configfile" "$dummyfile" "$dummyfile".elf

