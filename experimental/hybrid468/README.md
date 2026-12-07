# GTM 4.6.8 experimental: authorized audio

This is a maintainer-only test candidate, not a stable release. It patches the exact checksum-verified 4.6.7 installer because complete original TSX sources are not available in the current repository. No changes to main, the stable release, or the official release assets.

## Build
Download the named official Game-Theme-Music-4.6.7.zip from https://github.com/ValentineBSAA/Game-Theme-Music/releases/tag/V4.6.7. Use Python 3 and Node.js:

    python experimental/hybrid468/build.py Game-Theme-Music-4.6.7.zip Game-Theme-Music-4.6.8-test.zip

The builder rejects other inputs, applies exact-once patches, checks Python and JS syntax, checks all ZIP entries, and preserves bundled dependencies. It is not a clean TSX rebuild.

## First hardware test
1. Back up GTM settings/overrides and keep the 4.6.7 installer. Install the test ZIP using Decky manual ZIP install.
2. Choose a game in Steam Library, open its context menu, select Add authorized soundtrack. Enter a direct public HTTPS audio file URL (no query/fragment; no redirects; audio MIME required) you have permission to use. Confirm rights. Choose Assign without download.
3. Return to the game page. In GTM Settings > Playback & Interface, Authorized audio mode should be Hybrid. Test playback. Check that Download Storage has no new file.
4. Choose Offline, revisit the page: the unsaved direct track should not play. Then use Download and assign with the same URL. Test Offline with Wi-Fi disabled.
5. Switch to Streaming and enable Wi-Fi; verify the direct track plays remotely even if a saved copy exists. Hybrid should prefer the saved copy.
6. Test rapid page changes, sleep/wake, Wi-Fi loss, playlist transitions, visualizers, crossfade, ResonaDeck priority, Steam and Decky Store music, and legacy tracks. If any regression, reinstall the 4.6.7 ZIP; remove the experimental direct track assignments first to avoid unknown provider IDs in the older version.

## Deliberate scope
The new modes apply only to explicitly assigned authorized direct audio. Existing YouTube/KHInsider paths are unchanged; no new extraction integration or licensed catalog. No automatic downloading of new direct tracks. Private/NAS hosts, credentialed URLs, signed URLs, and redirects are not supported in this initial build. Streaming uses a tokenized localhost route, validates public destination addresses and pins DNS per request. Local-first selection is not a guarantee of seamless network-failure recovery. Existing global playlist manager, visualizer capture, actual SteamUI modal behavior and network cancellation need hardware verification. Bulk assignment is not implemented.

Do not publish this build or advertise legal clearance. Permission to stream/download depends on the rights and source terms; confirmation is not a license. Review the preexisting provider features separately. Full original source recovery is required before a production release.
