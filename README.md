# DualPad Manager

A profile-based Android input-routing experiment built on the existing Gamepad Bridge source.

## Goal

Save profiles that associate an Android application package with the input device(s) allowed to control it. Profiles are applied only while the manager is enabled.

## First development milestone

- Preserve the existing Shizuku, HID reading, mapping, and virtual Xbox/uinput implementation.
- Inspect the restored Android source before changing runtime behavior.
- Add saved per-app profiles and foreground-app matching.
- Add an explicit global mode for the Android interface outside configured apps.
- Verify that unauthorized devices are actually filtered before claiming per-app isolation works.

The original `main` branch remains unchanged. This development branch is `dualpad-profiles-v0.1`.
