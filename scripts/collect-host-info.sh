#!/usr/bin/env bash
# Run on the target X61. Read-only diagnostics; outputs may include system identifiers.
set -u
out="host-results/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$out"
uname -a > "$out/kernel.txt"
if command -v lspci >/dev/null 2>&1; then
  lspci -nn > "$out/pci-ids.txt" 2>&1
  lspci -tv > "$out/pci-tree.txt" 2>&1
  lspci -vv > "$out/pci-detail.txt" 2>&1
else
  printf '%s\n' 'lspci unavailable: install pciutils before collecting PCI evidence.' > "$out/pci-unavailable.txt"
fi
for item in product_name product_version board_name bios_version bios_date; do
  if [ -r "/sys/class/dmi/id/$item" ]; then
    cat "/sys/class/dmi/id/$item" > "$out/$item.txt"
  fi
done
dmesg > "$out/dmesg.txt" 2>&1 || printf '%s\n' 'dmesg restricted; collect separately with appropriate access.' >> "$out/dmesg.txt"
printf 'Saved diagnostics to %s\n' "$out"
