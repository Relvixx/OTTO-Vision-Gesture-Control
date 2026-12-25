# Troubleshooting

| Symptom | Check and action |
| --- | --- |
| Errno 16 / resource busy | Close Arduino Serial Monitor, Serial Plotter, other controller terminals. Inspect the owner; see below. |
| Permission denied on ttyUSB | Check device ownership and dialout membership. On Ubuntu, add your own user to dialout if needed and log out/in; do not run the controller as root. |
| Camera index out of range | Close video apps; inspect /dev/video* and select another valid camera index. |
| Errno 19, webcam and ESP32 disconnect | Treat as possible electrical/USB fault. Stop, disconnect robot power/USB, inspect kernel logs. Do not use auto-reconnect for motion. |
| Serial response too long, garbage, BOOT repeated | Check 115200 baud, correct firmware, power stability. Repeated boot/reset text can accompany supply or board faults. |
| Handshake rejected: motion locked | Expected in diagnostics-only firmware. Camera-only mode remains usable. |
| DONE but no translation / rotation | Software acknowledged completion, not a measured movement; check mounting, direction, balance, friction and power with a verified setup. |

## Read-only Linux checks

```bash
ls -l /dev/video* /dev/ttyUSB*
sudo fuser -v /dev/ttyUSB0
sudo fuser -v /dev/video*
sudo journalctl -k --since "10 minutes ago" | grep -Ei 'over-current|disconnect|reset|uvcvideo|cp210x|ttyUSB|xhci'
```

An identified stale Arduino monitor should be closed normally via the IDE. If the port persists, exit the IDE fully and verify the PID and process name; don't kill arbitrary processes or automatically run SIGKILL. If the device doesn't exist, disconnect the robot and investigate the electrical fault before reconnecting it. The controller only performs a read-only owner check and uses a cooperative exclusive lock on Linux.

Permission setup when required: `sudo usermod -aG dialout "$USER"`, then log out and in. Camera access may depend on desktop-session permissions. Use the actual device path listed by `bash run.sh --list-ports`.

The rotating `otto_diagnostics.log` is local; inspect it before sharing because it may contain paths and device details. A lack of kernel log events in the app is not proof that power is safe; some kernel journals are inaccessible to normal users.
