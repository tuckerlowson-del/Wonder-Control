# Wonder Control Recovery (WCR)

Wonder Control Recovery is a bootable, non-destructive hardware and Windows-startup diagnostic environment from Wonder Studios.

## What it does

- Boots independently of the installed Windows system.
- Starts a diagnostic scan automatically after Linux finishes booting.
- Records firmware/UEFI boot entries, CPU, memory modules, PCI/USB devices, disks, partitions, SMART/NVMe health data when supported, sensors, and kernel warnings/errors.
- Saves a timestamped report under `/var/log/wonder-control/`.
- Does not format, repartition, repair, or write to internal disks.
- Does not disable thermal, firmware, or electrical protection.

## Build the ISO

The ISO is built by GitHub Actions:

1. Open the repository's **Actions** tab.
2. Select **Build Wonder Control Recovery ISO**.
3. Choose **Run workflow** on the `wonder-control-recovery` branch.
4. Download the `wonder-control-recovery-iso` artifact when the workflow completes.

The workflow builds a Debian Live amd64 hybrid ISO suitable for UEFI and legacy BIOS boot where supported.

## Boot it

1. Use a separate USB flash drive (8 GB or larger recommended).
2. Write the ISO to the USB with a trusted image writer. This erases the selected USB, so verify the target drive carefully.
3. Connect the USB to the Connex.
4. Use the firmware's one-time boot menu and select the UEFI USB entry.
5. WCR scans automatically after boot.

For automatic startup on every power-on, set USB first in firmware boot order while the WCR USB is connected. Remove the USB or restore the internal drive as first boot option to return to normal Windows boot.

## Reports

The scan report is stored in `/var/log/wonder-control/` in the live session. Live-session logs are held in memory and disappear after shutdown. For a persistent copy, connect a second writable USB drive after boot and copy the report folder to it. The ISO boot USB itself is not a writable report destination.

## Important limitations

- Software cannot force a computer to remain powered on against firmware, thermal, battery, or electrical protection. WCR records evidence where available; it never suppresses protective shutdowns.
- SMART data and temperature sensors depend on hardware and USB bridge support. An unavailable reading is not proof that a component is faulty.
- The automatic scan is observational. It does not run destructive disk tests, automatic filesystem repairs, or memory stress tests.
- WCR cannot execute inside BIOS setup. It starts immediately after firmware hands control to the USB bootloader.

## Project structure

- `config/package-lists/`: live image packages
- `config/includes.chroot/`: scanner and systemd service
- `config/hooks/normal/`: enables automatic scanning in the live image
- `.github/workflows/`: reproducible ISO build

## License

MIT. See the parent repository license.
