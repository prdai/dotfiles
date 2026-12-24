# lact

LACT daemon configuration for NVIDIA GPU fan control on Linux (Wayland-compatible via NVML). Keeps fans at a 50% floor up to 65C and ramps linearly to 100% by 88C.

## Install

```bash
sudo pacman -S --needed lact
sudo install -m 0644 -o root -g root ~/.dotfiles/lact/config.yaml /etc/lact/config.yaml
sudo systemctl enable --now lactd
```

If setting up on a different GPU or PCI slot, run `lact cli list-gpus` and update the key under `gpus:` in `config.yaml`.

## Verify

```bash
lact cli stats
journalctl -u lactd -n 20
```

## Revert to stock auto fans

```bash
sudo systemctl disable --now lactd
```
