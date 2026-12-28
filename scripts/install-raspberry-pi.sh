#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${CHAPTER_REPO_URL:-https://github.com/Mgns55/franz-hoerbuch.git}"
RELEASE_REF="${CHAPTER_RELEASE_REF:-v0.9.2}"
INSTALL_USER="${CHAPTER_INSTALL_USER:-chapter}"
INSTALL_DIR="${CHAPTER_INSTALL_DIR:-}"
ASSUME_YES=0
NO_REBOOT=0
FORCE=0

APT_PACKAGES=(
  git
  curl
  avahi-daemon
  network-manager
  rfkill
  gpiod
  fonts-dejavu-core
  python3-pil
  python3-spidev
  python3-gpiozero
  python3-lgpio
  alsa-utils
  espeak-ng
  gstreamer1.0-alsa
  python3-gi
  python3-gst-1.0
  gir1.2-gstreamer-1.0
  gstreamer1.0-plugins-base
  gstreamer1.0-plugins-good
  gstreamer1.0-plugins-bad
  gstreamer1.0-libav
  dnsmasq-base
  bluez
  bluez-alsa-utils
  i2c-tools
  python3-paho-mqtt
)

SERVICES=(
  audiobookshelf-player-boot-config.service
  audiobookshelf-player-boot-splash.service
  audiobookshelf-player-oled.service
  audiobookshelf-player-setup.service
  audiobookshelf-player-port80-forward.service
  audiobookshelf-player-bluetooth-unblock.service
  audiobookshelf-player-mqtt.service
)

usage() {
  cat <<EOF
Install Chapter Player for Audiobookshelf on Raspberry Pi OS.

Usage:
  scripts/install-raspberry-pi.sh [options]

Options:
  --yes              Do not prompt; reboot automatically at the end.
  --no-reboot        Do not reboot at the end.
  --force            Skip the Raspberry Pi hardware check.
  --repo-url URL     Git repository to clone. Default: ${REPO_URL}
  --release-ref REF  Release tag or commit to install. Default: ${RELEASE_REF}
  --user USER        Service user. Default: ${INSTALL_USER}
  --install-dir DIR  Install directory. Default: /home/${INSTALL_USER}/audiobookshelf-player
  -h, --help         Show this help.

Environment overrides:
  CHAPTER_REPO_URL
  CHAPTER_RELEASE_REF
  CHAPTER_INSTALL_USER
  CHAPTER_INSTALL_DIR
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --yes)
      ASSUME_YES=1
      shift
      ;;
    --no-reboot)
      NO_REBOOT=1
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --repo-url)
      REPO_URL="${2:?Missing value for --repo-url}"
      shift 2
      ;;
    --release-ref)
      RELEASE_REF="${2:?Missing value for --release-ref}"
      shift 2
      ;;
    --user)
      INSTALL_USER="${2:?Missing value for --user}"
      shift 2
      ;;
    --install-dir)
      INSTALL_DIR="${2:?Missing value for --install-dir}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$INSTALL_DIR" ]]; then
  INSTALL_DIR="/home/${INSTALL_USER}/audiobookshelf-player"
fi

log() {
  printf '\n==> %s\n' "$*"
}

warn() {
  printf 'Warning: %s\n' "$*" >&2
}

die() {
  printf 'Error: %s\n' "$*" >&2
  exit 1
}

sudo_run() {
  if [[ "${EUID}" -eq 0 ]]; then
    "$@"
  else
    sudo "$@"
  fi
}

as_install_user() {
  if command -v sudo >/dev/null 2>&1; then
    sudo -u "$INSTALL_USER" -H "$@"
    return
  fi
  if [[ "${EUID}" -eq 0 ]] && command -v runuser >/dev/null 2>&1; then
    runuser -u "$INSTALL_USER" -- env HOME="$(install_home)" "$@"
    return
  fi
  die "sudo or runuser is required to run commands as ${INSTALL_USER}."
}

require_raspberry_pi() {
  if [[ "$FORCE" -eq 1 ]]; then
    return
  fi
  if [[ ! -r /proc/device-tree/model ]]; then
    die "This installer is intended for Raspberry Pi OS. Re-run with --force to skip this check."
  fi
  local model
  model="$(tr -d '\0' </proc/device-tree/model)"
  case "$model" in
    Raspberry\ Pi*)
      log "Detected ${model}"
      ;;
    *)
      die "This does not look like a Raspberry Pi (${model}). Re-run with --force to skip this check."
      ;;
  esac
}

require_sudo() {
  if [[ "${EUID}" -eq 0 ]]; then
    return
  fi
  if ! command -v sudo >/dev/null 2>&1; then
    die "sudo is required."
  fi
  sudo -v
}

boot_config_path() {
  if [[ -n "${CHAPTER_BOOT_CONFIG:-}" ]]; then
    printf '%s\n' "$CHAPTER_BOOT_CONFIG"
  elif [[ -f /boot/firmware/config.txt ]]; then
    printf '%s\n' /boot/firmware/config.txt
  elif [[ -f /boot/config.txt ]]; then
    printf '%s\n' /boot/config.txt
  else
    die "Could not find /boot/firmware/config.txt or /boot/config.txt."
  fi
}

ensure_user() {
  log "Preparing ${INSTALL_USER} user"
  if ! id "$INSTALL_USER" >/dev/null 2>&1; then
    sudo_run adduser --disabled-password --gecos "" "$INSTALL_USER"
  fi

  local groups=()
  local group
  for group in audio gpio spi i2c input video netdev bluetooth; do
    if getent group "$group" >/dev/null 2>&1; then
      groups+=("$group")
    fi
  done

  if [[ "${#groups[@]}" -gt 0 ]]; then
    local joined
    joined="$(IFS=,; printf '%s' "${groups[*]}")"
    sudo_run usermod -aG "$joined" "$INSTALL_USER"
  fi
}

install_home() {
  getent passwd "$INSTALL_USER" | cut -d: -f6
}

prepare_storage_directories() {
  log "Preparing Chapter storage"
  local home_dir
  home_dir="$(install_home)"
  local config_dir="${home_dir}/.config/abs-kids-player"
  local state_dir="${home_dir}/.local/state/abs-kids-player"
  sudo_run install -d -m 0700 -o "$INSTALL_USER" -g "$INSTALL_USER" "$config_dir" "$state_dir"
  sudo_run chown -R "$INSTALL_USER:$INSTALL_USER" "$config_dir" "$state_dir"
}

packages_ready() {
  # Every named package completely installed? Asks dpkg only, which takes about a second.
  local states
  states="$(dpkg-query -W -f='${db:Status-Status}\n' "$@" 2>/dev/null)" || return 1
  [[ -n "$states" ]] && ! grep -qvx installed <<<"$states"
}

install_packages() {
  # Nothing new needed: an update does not have to read all package lists, which takes
  # minutes on a small Pi. A package that was cut off half way still gets the full treatment.
  if [[ -z "$(dpkg --audit 2>&1)" ]] && packages_ready "${APT_PACKAGES[@]}"; then
    log "All system packages are there"
    packages_ready squeezelite || install_music_speaker
    return
  fi
  log "Installing system packages"
  # an update that was cut off by a restart may have left packages half installed
  sudo_run dpkg --configure -a || true
  sudo_run apt-get update
  sudo_run env DEBIAN_FRONTEND=noninteractive apt-get install -y "${APT_PACKAGES[@]}"
  install_music_speaker
}

sync_project() {
  log "Installing project into ${INSTALL_DIR}"
  sudo_run install -d -o "$INSTALL_USER" -g "$INSTALL_USER" "$(dirname "$INSTALL_DIR")"

  if [[ -d "${INSTALL_DIR}/.git" ]]; then
    sudo_run chown -R "$INSTALL_USER:$INSTALL_USER" "$INSTALL_DIR"
    # An existing checkout may come from another fork (e.g. the original chrismtopher/chapter):
    # always point it at the repository this installer belongs to.
    as_install_user git -C "$INSTALL_DIR" remote set-url origin "$REPO_URL"
    as_install_user git -C "$INSTALL_DIR" fetch --force --tags origin
    as_install_user git -C "$INSTALL_DIR" checkout --force --detach "$RELEASE_REF"
    return
  fi

  if [[ -e "$INSTALL_DIR" ]]; then
    die "${INSTALL_DIR} already exists but is not a Git checkout. Move it aside or set CHAPTER_INSTALL_DIR."
  fi

  as_install_user git clone --no-checkout "$REPO_URL" "$INSTALL_DIR"
  as_install_user git -C "$INSTALL_DIR" checkout --detach "$RELEASE_REF"
}

configure_spi_and_i2s() {
  log "Configuring SPI and I2S audio"
  local config_path
  config_path="$(boot_config_path)"
  # Writes only if something is missing, and so that a power cut cannot leave half a file
  # (raspi-config rewrites config.txt every time, so it is not used here).
  sudo_run bash -c 'cd "$1" && PYTHONDONTWRITEBYTECODE=1 python3 -m abs_kids_player.boot_config ensure --config "$2"' \
    bash "$INSTALL_DIR" "$config_path"
  # The battery board (PiSugar) is read through /dev/i2c-1.
  local tmp
  tmp="$(mktemp)"
  printf 'i2c-dev\n' >"$tmp"
  sudo_run install -d /etc/modules-load.d
  sudo_run install -m 0644 "$tmp" /etc/modules-load.d/franz-i2c.conf
  rm -f "$tmp"
}

install_music_speaker() {
  # The sound part of "Loudspeaker for Music Assistant". The player starts it itself, and only
  # when it is switched on in the web app - so the package's own service must never run.
  log "Installing the loudspeaker for Music Assistant"
  sudo_run systemctl mask squeezelite.service || true
  sudo_run env DEBIAN_FRONTEND=noninteractive apt-get install -y squeezelite \
    || warn "squeezelite could not be installed; everything else works without it."
}

install_asound_config() {
  log "Installing ALSA config"
  local tmp
  tmp="$(mktemp)"
  cat >"$tmp" <<'EOF'
pcm.speakerbonnet {
   type hw
   card MAX98357A
}

pcm.!default {
   type plug
   slave.pcm "dmixer"
}

pcm.dmixer {
   type dmix
   ipc_key 1024
   ipc_perm 0666
   slave {
     pcm "speakerbonnet"
     period_time 0
     period_size 1024
     buffer_size 8192
     rate 44100
     channels 2
   }
}

ctl.dmixer {
  type hw
  card MAX98357A
}

# Optional headphone socket on the Pi's 3.5 mm jack
pcm.headphones {
   type plug
   slave.pcm "hpdmixer"
}

pcm.hpdmixer {
   type dmix
   ipc_key 2048
   ipc_perm 0666
   slave {
     pcm "hw:Headphones"
     period_time 0
     period_size 1024
     buffer_size 8192
     rate 44100
     channels 2
   }
}
EOF
  sudo_run install -m 0644 "$tmp" /etc/asound.conf
  rm -f "$tmp"
}

install_services() {
  log "Installing systemd services"
  local deploy_dir="${INSTALL_DIR}/deploy"
  [[ -d "$deploy_dir" ]] || die "Missing deploy directory at ${deploy_dir}."
  local home_dir
  home_dir="$(install_home)"
  local tmpdir
  tmpdir="$(mktemp -d)"

  render_unit "${deploy_dir}/audiobookshelf-player-boot-config.service" "${tmpdir}/audiobookshelf-player-boot-config.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-boot-splash.service" "${tmpdir}/audiobookshelf-player-boot-splash.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-oled.service" "${tmpdir}/audiobookshelf-player-oled.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-setup-system.service" "${tmpdir}/audiobookshelf-player-setup.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-bluetooth-unblock.service" "${tmpdir}/audiobookshelf-player-bluetooth-unblock.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-update.service" "${tmpdir}/audiobookshelf-player-update.service" "$home_dir"
  render_unit "${deploy_dir}/audiobookshelf-player-mqtt.service" "${tmpdir}/audiobookshelf-player-mqtt.service" "$home_dir"

  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-boot-config.service" /etc/systemd/system/
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-boot-splash.service" /etc/systemd/system/
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-oled.service" /etc/systemd/system/
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-setup.service" /etc/systemd/system/audiobookshelf-player-setup.service
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-bluetooth-unblock.service" /etc/systemd/system/
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-update.service" /etc/systemd/system/
  sudo_run install -m 0644 "${tmpdir}/audiobookshelf-player-mqtt.service" /etc/systemd/system/
  install_power_sudoers
  install_log_rotation
  install_wifi_powersave_off
  sudo_run install -m 0755 "${deploy_dir}/audiobookshelf-player-port80-proxy" /usr/local/sbin/audiobookshelf-player-port80-proxy
  sudo_run install -m 0644 "${deploy_dir}/audiobookshelf-player-port80-forward.service" /etc/systemd/system/

  sudo_run install -d /etc/NetworkManager/dnsmasq-shared.d
  sudo_run install -m 0644 "${deploy_dir}/audiobookshelf-player-captive-portal-dnsmasq.conf" \
    /etc/NetworkManager/dnsmasq-shared.d/audiobookshelf-player-captive-portal.conf

  sudo_run systemctl daemon-reload
  sudo_run systemctl enable "${SERVICES[@]}"
  sudo_run systemctl enable --now bluealsa.service
  # The player and the web page are restarted by the updater. Home Assistant's bridge is not part
  # of what the family sees, so it can change over right here (only if it runs already).
  sudo_run systemctl try-restart audiobookshelf-player-mqtt.service || true
  rm -rf "$tmpdir"
}

install_power_sudoers() {
  # Lets the player shut the Pi down cleanly when the battery is empty.
  local tmp
  tmp="$(mktemp)"
  printf '%s ALL=(root) NOPASSWD: /usr/bin/systemctl poweroff\n' "$INSTALL_USER" >"$tmp"
  if command -v visudo >/dev/null 2>&1 && ! visudo -cf "$tmp" >/dev/null 2>&1; then
    warn "Could not validate the power-off sudoers rule; skipping it."
    rm -f "$tmp"
    return
  fi
  sudo_run install -m 0440 "$tmp" /etc/sudoers.d/chapter-power
  rm -f "$tmp"
}

install_wifi_powersave_off() {
  # The Pi's Wi-Fi power saving lets the chip doze: the player stays "connected" in the
  # router but stops answering (setup page unreachable, streams stall). Turn it off.
  local tmp
  tmp="$(mktemp)"
  printf '[connection]\nwifi.powersave = 2\n' >"$tmp"
  sudo_run install -d /etc/NetworkManager/conf.d
  sudo_run install -m 0644 "$tmp" /etc/NetworkManager/conf.d/chapter-wifi-powersave.conf
  rm -f "$tmp"
}

install_log_rotation() {
  # The player logs to files in the user's home; keep them small on the SD card.
  local tmp
  tmp="$(mktemp)"
  cat >"$tmp" <<EOF_ROTATE
/home/${INSTALL_USER}/audiobookshelf-player-*.log {
  size 2M
  rotate 3
  compress
  missingok
  notifempty
  copytruncate
}
EOF_ROTATE
  sudo_run install -m 0644 "$tmp" /etc/logrotate.d/chapter-player
  rm -f "$tmp"
}

sed_replacement() {
  printf '%s' "$1" | sed 's/[&|]/\\&/g'
}

render_unit() {
  local source="$1"
  local target="$2"
  local home_dir="$3"
  local escaped_install_dir escaped_home_dir escaped_user
  escaped_install_dir="$(sed_replacement "$INSTALL_DIR")"
  escaped_home_dir="$(sed_replacement "$home_dir")"
  escaped_user="$(sed_replacement "$INSTALL_USER")"
  sed \
    -e "s|/home/chapter/audiobookshelf-player|__CHAPTER_INSTALL_DIR__|g" \
    -e "s|/home/chapter|${escaped_home_dir}|g" \
    -e "s|__CHAPTER_INSTALL_DIR__|${escaped_install_dir}|g" \
    -e "s|^User=chapter$|User=${escaped_user}|g" \
    -e "s|CHAPTER_INSTALL_USER=chapter|CHAPTER_INSTALL_USER=${escaped_user}|g" \
    -e "s|ABS_KIDS_PLAYER_STORAGE_OWNER=chapter|ABS_KIDS_PLAYER_STORAGE_OWNER=${escaped_user}|g" \
    "$source" >"$target"
}

verify_python_entrypoints() {
  log "Checking Python entry points"
  as_install_user bash -c 'cd "$1" && python3 -m abs_kids_player.setup_server --help >/dev/null' bash "$INSTALL_DIR"
  as_install_user bash -c 'cd "$1" && python3 -m abs_kids_player.oled_service --help >/dev/null' bash "$INSTALL_DIR"
}

maybe_reboot() {
  if [[ "$NO_REBOOT" -eq 1 ]]; then
    log "Install complete. Reboot later with: sudo reboot"
    return
  fi

  if [[ "$ASSUME_YES" -eq 1 ]]; then
    log "Install complete. Rebooting now."
    sudo_run reboot
    return
  fi

  log "Install complete."
  if [[ -t 0 ]]; then
    read -r -p "Reboot now? [y/N] " answer
    case "$answer" in
      y|Y|yes|YES)
        sudo_run reboot
        ;;
      *)
        echo "Reboot later with: sudo reboot"
        ;;
    esac
  else
    echo "Reboot with: sudo reboot"
  fi
}

main() {
  require_raspberry_pi
  require_sudo
  install_packages
  ensure_user
  prepare_storage_directories
  sync_project
  configure_spi_and_i2s
  install_asound_config
  install_services
  verify_python_entrypoints
  # everything on the card before anyone pulls the plug
  sync
  maybe_reboot
}

main "$@"
