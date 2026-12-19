# ST Companion

![ST Companion](custom_components/st_companion/brand/icon.png)

This custom integration brings selected SmartThings devices into Home Assistant. The [ST Companion app](https://github.com/andrzejmarek/ha-st-companion-addon) manages the Samsung session, polling and command delivery. The integration uses a signed local connection to the app. Device updates still depend on Samsung cloud access.

## Installation

1. Install and start the [app](https://github.com/andrzejmarek/ha-st-companion-addon). Sign in, select your devices and check that readings appear in the app.
2. Open **Settings → Marketplace → Menu → Custom repositories → Add from link**. Paste `https://github.com/andrzejmarek/ha-st-companion-integration` and choose **Integration** if prompted. On systems with HACS, use **HACS → Custom repositories** instead.
3. Download **ST Companion**, check your configuration and restart Home Assistant.
4. Open **Settings → Devices & services → Add integration** and search for **ST Companion**. Add one entry per Home Assistant installation.
5. In step 4 of the app wizard, choose **Generate code**. You can also use **Settings → Pair with Home Assistant → Generate code**. Paste the one-time code into the setup form within five minutes. A valid existing pairing is reused automatically.

To pair again, open the existing entry’s menu in **Devices & services → ST Companion** and choose **Reconfigure**. Generate a new code in the app. Do not remove the integration first.

## What appears in Home Assistant

Depending on reported capabilities, devices can expose sensors, binary sensors, buttons, switches, lights, selectors, numbers and media players. Select additional reported attributes in the app. Device names follow your account. The interface and standard entity labels support English and Polish. Vendor attribute paths and raw values remain unchanged.

**Refresh** requests a new read. Commands affect real devices. Availability depends on device state, model, remote control settings and Samsung permissions. Review permissions before exposing entities to automations or voice assistants.

If the app is signed out or waiting for Samsung sign-in, device entities become unavailable. Diagnostics remain visible. Reconnect in the app under **Settings → Samsung account**. Pairing is separate and can be verified in step 4 of the app wizard.

## Troubleshooting

If setup fails, verify that the app is running and both pairing keys match. Version 0.6.x uses protocol 1 and rejects stale or unsigned snapshots. Check **Diagnostics** in the app for authorization and rate limits. Keep backups private. Do not include keys, sign-in URLs, snapshots or device IDs in public issues.

Install `cryptography` in your test environment. Run offline tests with `python3 -m unittest discover -s tests`. The app and integration have their own releases. Update both if the protocol changes.

Independent community project. No affiliation with Samsung or the Home Assistant project.
