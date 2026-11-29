#!/usr/bin/env bash
set -Eeuo pipefail

# Idempotently prepare the dedicated GCE persistent disk for RAG data.
DISK="${RAG_LVM_DEVICE:-/dev/disk/by-id/google-rag-lvm-disk}"
VG="vg_rag"

if [[ $EUID -ne 0 ]]; then echo "Run as root." >&2; exit 1; fi
if [[ ! -b "$DISK" ]]; then echo "Missing data disk: $DISK" >&2; exit 1; fi
apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y lvm2 e2fsprogs

# Never initialize a mounted disk, a partitioned disk, or unknown existing data.
if lsblk -nrpo MOUNTPOINT "$DISK" | grep -q '[^[:space:]]'; then
  echo "$DISK or a child is mounted; refusing to modify it." >&2
  exit 1
fi
if lsblk -nrpo TYPE "$DISK" | grep -q '^part$'; then
  echo "$DISK contains partitions; refusing to modify it." >&2
  exit 1
fi
if ! pvs "$DISK" >/dev/null 2>&1; then
  if wipefs -n "$DISK" | grep -q .; then
    echo "$DISK has existing signatures; inspect it before proceeding." >&2
    exit 1
  fi
  pvcreate "$DISK"
fi
if ! vgs "$VG" >/dev/null 2>&1; then
  vgcreate "$VG" "$DISK"
fi

if ! lvs "$VG/lv_db" >/dev/null 2>&1; then lvcreate -L 15G -n lv_db "$VG"; fi
if ! lvs "$VG/lv_models" >/dev/null 2>&1; then lvcreate -L 30G -n lv_models "$VG"; fi

ensure_mount() {
  local device="$1" target="$2" fs_type uuid tmp
  fs_type="$(blkid -s TYPE -o value "$device" 2>/dev/null || true)"
  if [[ -z "$fs_type" ]]; then
    mkfs.ext4 -F "$device"
  elif [[ "$fs_type" != ext4 ]]; then
    echo "Unexpected filesystem $fs_type on $device" >&2
    exit 1
  fi
  uuid="$(blkid -s UUID -o value "$device")"
  [[ -n "$uuid" ]] || { echo "No filesystem UUID for $device" >&2; exit 1; }
  mkdir -p "$target"
  if ! awk -v u="$uuid" -v m="$target" '$1 == "UUID=" u && $2 == m { found=1 } END { exit !found }' /etc/fstab; then
    tmp="$(mktemp)"
    awk -v m="$target" '$2 != m { print }' /etc/fstab > "$tmp"
    printf 'UUID=%s %s ext4 defaults,nofail 0 2\n' "$uuid" "$target" >> "$tmp"
    cat "$tmp" > /etc/fstab
    rm -f "$tmp"
  fi
}
ensure_mount "/dev/$VG/lv_db" /data/db
ensure_mount "/dev/$VG/lv_models" /models
mount -a
mkdir -p /data/db/qdrant

# Preserve one named point-in-time snapshot across reboots.
if ! lvs "$VG/lv_db_snapshot" >/dev/null 2>&1; then
  lvcreate --snapshot --size 3G --name lv_db_snapshot "$VG/lv_db"
fi
lvs -o lv_name,lv_size,origin,data_percent "$VG"
findmnt /data/db
findmnt /models
