# ST Companion

![ST Companion](custom_components/st_companion/brand/icon.png)

This custom integration brings selected SmartThings devices into Home Assistant. The [ST Companion app](https://github.com/andrzejmarek/ha-st-companion-addon) manages the Samsung session, polling and command delivery. The integration uses a signed local connection to the app. Device updates still depend on Samsung cloud access.

## Installation

1. Install and [pair the app](https://github.com/andrzejmarek/ha-st-companion-addon#pairing). Sign in, select your devices and check that readings appear in the app.
2. [Add this repository to HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=andrzejmarek&repository=ha-st-companion-integration&category=integration) or open **HACS → Custom repositories**. Paste `https://github.com/andrzejmarek/ha-st-companion-integration` and choose **Integration**.
3. Download **ST Companion** in HACS, check your configuration and restart Home Assistant.
4. Open **Settings → Devices & services → Add integration** and search for **ST Companion**. Add one entry per Home Assistant installation.

## What appears in Home Assistant

Depending on reported capabilities, devices can expose sensors, binary sensors, buttons, switches, lights, selectors, numbers and media players. Select additional reported attributes in the app. Device names follow your account. The interface and standard entity labels support English and Polish. Vendor attribute paths and raw values remain unchanged.

**Refresh** requests a new read. Commands affect real devices. Availability depends on device state, model, remote control settings and Samsung permissions. Review permissions before exposing entities to automations or voice assistants.

## Troubleshooting

If setup fails, verify that the app is running and both pairing keys match. Version 0.6.0 uses protocol 1 and rejects stale or unsigned snapshots. Check **Diagnostics** in the app for authorization and rate limits. Keep backups private. Do not include keys, sign-in URLs, snapshots or device IDs in public issues.

Run offline tests with `python3 -m unittest discover -s tests`. The app and integration have their own releases. Update both if the protocol changes.

Independent community project. No affiliation with Samsung or the Home Assistant project.
