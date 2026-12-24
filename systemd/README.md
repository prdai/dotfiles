# systemd

User- and system-level systemd units for Linux machines.

## User services

```bash
ln -sf ~/.dotfiles/systemd/user/obsidian-sync.service ~/.config/systemd/user/obsidian-sync.service
systemctl --user daemon-reload
systemctl --user enable --now obsidian-sync.service
```

## System services

Install root-owned copies into `/usr/local/bin` and `/etc/systemd/system` rather than symlinking into `~/.dotfiles`.

```bash
sudo install -m 0755 -o root -g root ~/.dotfiles/scripts/nvidia-fan-curve.py /usr/local/bin/nvidia-fan-curve
sudo install -m 0644 -o root -g root ~/.dotfiles/systemd/system/nvidia-fan-curve.service /etc/systemd/system/nvidia-fan-curve.service
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-fan-curve.service
```

Verify live fan state and logs:

```bash
/usr/local/bin/nvidia-fan-curve --status
journalctl -u nvidia-fan-curve.service -n 20
```

Stop or remove:

```bash
sudo systemctl stop nvidia-fan-curve.service
sudo systemctl disable --now nvidia-fan-curve.service
sudo rm /etc/systemd/system/nvidia-fan-curve.service /usr/local/bin/nvidia-fan-curve
sudo systemctl daemon-reload
```

## Files

- `user/obsidian-sync.service`: runs obsidian vault git sync script on session start and stop.
- `system/nvidia-fan-curve.service`: runs `/usr/local/bin/nvidia-fan-curve` as root to keep NVIDIA GPU fans at a 50% floor with a thermal ramp up to 100% under load (restores automatic fan control on stop).
