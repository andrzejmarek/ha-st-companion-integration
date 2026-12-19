# ST Companion

![ST Companion](custom_components/st_companion/brand/icon.png)

This custom integration brings selected SmartThings devices into Home Assistant. The [ST Companion app](https://github.com/andrzejmarek/ha-st-companion-addon) manages the Samsung session, polling and command delivery. The integration uses a signed local connection to the app. Device updates still depend on Samsung cloud access.

## Installation

Use Home Assistant OS with Supervisor on amd64 or aarch64. Back up before upgrading.

1. Open **Settings → Marketplace → Menu → Custom repositories → Add from link**. Paste `https://github.com/andrzejmarek/ha-st-companion-integration`. On systems with HACS, use **HACS → Custom repositories** and select **Integration**.
2. Download **ST Companion**, check your configuration and restart Home Assistant.
3. In **Settings → Devices & services**, accept the discovery prompt or choose **Add integration → ST Companion**. Choose **Connect automatically**. If needed, Supervisor adds the [app repository](https://github.com/andrzejmarek/ha-st-companion-addon), builds the app and starts it. This may take several minutes.
4. Open **Settings → Apps → ST Companion → Open web UI**. For a new installation, sign in to Samsung and select devices. Entities appear as readings arrive.

## Pairing and recovery

- **App already installed** — setup reuses it and starts it if stopped. A valid local pairing is reused on initial setup. Discovery alone never installs software. Installing the app does not download the custom integration.
- **Integration already configured** — use **Reconfigure → Connect automatically** to re-establish pairing, including after app removal. Keep the existing entry to preserve entity IDs. Normal updates need no reconfiguration.
- **Manual fallback** — select **Use a code**. In the running app, open **Settings → Home Assistant** or step 4 of the wizard, choose **Generate code** and paste it within five minutes.
- **Older version, local build or multiple copies** — update the app in the store or use a code from the intended instance. Automatic setup never replaces or upgrades an existing app. Only run one instance because the snapshot path is shared.

## What appears in Home Assistant

Depending on reported capabilities, devices can expose sensors, binary sensors, buttons, switches, lights, selectors, numbers and media players. Select additional reported attributes in the app. Device names follow your account. The interface and standard entity labels support English and Polish. Vendor attribute paths and raw values remain unchanged.

**Refresh** requests a new read. Commands affect real devices. Availability depends on device state, model, remote control settings and Samsung permissions. Review permissions before exposing entities to automations or voice assistants.

If the app is signed out or waiting for Samsung sign-in, device entities become unavailable. Diagnostics remain visible. Reconnect in the app under **Settings → Samsung account**. Pairing is separate and can be verified in step 4 of the app wizard.

## Troubleshooting

If setup fails, verify that the app is running and both pairing keys match. The integration uses protocol 1 and rejects stale or unsigned snapshots. Check **Diagnostics** in the app for authorization and rate limits. Keep backups private. Do not include keys, sign-in URLs, snapshots or device IDs in public issues.

Install `cryptography` in your test environment. Run offline tests with `python3 -m unittest discover -s tests`. The app and integration have their own releases. Update both if the protocol changes.

Independent community project. No affiliation with Samsung or the Home Assistant project.
