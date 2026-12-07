#!/usr/bin/env python3
"""Build a separate experimental GTM 4.6.8 ZIP from the authentic 4.6.7 installer."""
import argparse, copy, hashlib, json, os, pathlib, shutil, subprocess, tempfile, zipfile

BASE = "e287f1905c4981537e2756a0827b4bc3eb4364bc30db43d8f987690814ba166d"
JS_EDITS = [
  [
    "const GTM_VERSION = \"4.6.7\";",
    "const GTM_VERSION = \"4.6.8\";"
  ],
  [
    "    volume: 1,\n    masterVolume: 1,",
    "    volume: 1,\n    masterVolume: 1,\n    directPlaybackMode: 'hybrid',"
  ],
  [
    "        contextMenuShowMusic: value?.contextMenuShowMusic !== false,",
    "        directPlaybackMode: ['hybrid','offline','stream'].includes(value?.directPlaybackMode) ? value.directPlaybackMode : 'hybrid',\n        contextMenuShowMusic: value?.contextMenuShowMusic !== false,"
  ],
  [
    "function inferProvider(id) {",
    "function inferProvider(id) {\n    if (String(id).startsWith('gtmremote:')) return 'authorized_direct';"
  ],
  [
    "function getResolverForMediaId(id, fallbackProvider) {",
    "const GTM468_PREFIX = 'gtmremote:';\nconst GTM468_BLOCKED = ['youtube.com','youtu.be','googlevideo.com','khinsider.com','spotify.com','soundcloud.com','apple.com','deezer.com','tidal.com','amazonmusic.com'];\nfunction gtm468ValidateLink(raw) {\n    try {\n        const u = new URL(String(raw || '').trim());\n        const h = u.hostname.toLowerCase().replace(/\\.$/,'');\n        if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || u.port ||\n            !/^[a-z0-9-]+(?:\\.[a-z0-9-]+)+$/.test(h) || /^\\d+(?:\\.\\d+)+$/.test(h) ||\n            /\\.(local|localhost|internal|test|invalid|example)$/.test(h) ||\n            GTM468_BLOCKED.some(d => h === d || h.endsWith('.'+d)) ||\n            !/\\.(mp3|m4a|ogg|opus|wav|flac|aac|webm)$/i.test(u.pathname) || u.href.length > 2000) return '';\n        return u.href;\n    } catch (_) { return ''; }\n}\nfunction gtm468Id(url) { return GTM468_PREFIX + encodeURIComponent(url); }\nfunction gtm468Url(id) {\n    try { return String(id).startsWith(GTM468_PREFIX) ? gtm468ValidateLink(decodeURIComponent(String(id).slice(GTM468_PREFIX.length))) : ''; } catch (_) { return ''; }\n}\nasync function gtm468Resolve(id, mode = snapshot$1.directPlaybackMode) {\n    const url = gtm468Url(id);\n    if (!url) return undefined;\n    if (mode !== 'stream') {\n        try { const local = await call('local_audio_url', id); if (local) return gtmV401InstantLocalUrl(local); } catch (_) {}\n    }\n    if (mode === 'offline') return undefined;\n    try { return await call('create_preview_url', url, id, 'authorized_direct') || undefined; } catch (_) { return undefined; }\n}\nclass Gtm468DirectResolver extends AudioResolver {\n    async *getYouTubeSearchResults() {}\n    async getAudioUrlFromVideo(video) { return await gtm468Resolve(video.id); }\n    async isDownloaded(video) { return await call('local_audio_exists', video.id); }\n    async downloadAudio() { return false; } // Only the explicitly consented dialog can save a copy.\n}\n\nfunction getResolverForMediaId(id, fallbackProvider) {\n    if (String(id).startsWith(GTM468_PREFIX)) return new Gtm468DirectResolver();"
  ],
  [
    "async function resolveTrack(track, tracks) {",
    "async function resolveTrack(track, tracks) {\n            if (String(track.id).startsWith(GTM468_PREFIX)) {\n                const direct = await gtm468Resolve(track.id, settings.directPlaybackMode);\n                if (cancelled || !direct) return false;\n                setAudio({videoId:track.id,audioUrl:direct,tracks,activeIndex:tracks.findIndex(t=>t.id===track.id)});\n                return true;\n            }"
  ],
  [
    "        settings.notifications\n    ]);\n    return { audio, loading };",
    "        settings.notifications,\n        settings.directPlaybackMode\n    ]);\n    return { audio, loading };"
  ],
  [
    "async function gtmResolveAssignedTrackUrl(track, options = {}) {\n    const id = String(track?.id || '');",
    "async function gtmResolveAssignedTrackUrl(track, options = {}) {\n    const id = String(track?.id || '');\n    if (id.startsWith(GTM468_PREFIX)) return await gtm468Resolve(id);"
  ],
  [
    "window.SP_REACT.createElement(Gtm430SectionGate,{title:'Playback & Interface',defaultOpen:true},",
    "window.SP_REACT.createElement(Gtm430SectionGate,{title:'Playback & Interface',defaultOpen:true},\n            window.SP_REACT.createElement(DFL.PanelSectionRow,null,\n                window.SP_REACT.createElement(DFL.DropdownItem,{label:'Direct-link playback',description:'Applies only to authorized direct soundtracks. Existing providers keep their current behavior.',\n                    rgOptions:[{label:'Hybrid (local first)',data:'hybrid'},{label:'Offline only',data:'offline'},{label:'Stream only',data:'stream'}],\n                    selectedOption:settings.directPlaybackMode,onChange:v=>void updateSettings('directPlaybackMode',v.data)})),"
  ],
  [
    "function ChangeMusicButton({ appId }) {",
    "function Gtm468DirectModal({appId, closeModal}) {\n    const h = window.SP_REACT.createElement;\n    const [url,setUrl] = SP_REACT.useState('');\n    const [title,setTitle] = SP_REACT.useState('');\n    const [consent,setConsent] = SP_REACT.useState(false);\n    const [busy,setBusy] = SP_REACT.useState(false);\n    const [status,setStatus] = SP_REACT.useState('');\n    async function save(download) {\n        const clean = gtm468ValidateLink(url);\n        if (!clean || !title.trim() || !consent || busy) return;\n        setBusy(true);\n        try {\n            const id = gtm468Id(clean);\n            if (download) {\n                setStatus('Saving authorized audio...');\n                if (!await call('download_authorized_audio',clean,id,title.trim())) throw new Error('Download did not complete.');\n            }\n            await addTrack(appId,{id,title:title.trim().slice(0,160),provider:'authorized_direct'},true);\n            await updateCache(appId,{mode:'manual'});\n            toaster.toast({title:'Direct soundtrack assigned',body:'Reopen the game page to hear it.'});\n            closeModal?.();\n        } catch (e) { setStatus(String(e?.message || e || 'Could not save').slice(0,220)); }\n        finally { setBusy(false); }\n    }\n    return h(DFL.ModalRoot,{onCancel:busy?undefined:closeModal},\n        h('div',{style:{padding:'16px',display:'flex',flexDirection:'column',gap:'12px'}},\n            h('h2',null,'Add authorized direct soundtrack'),\n            h('p',null,'Use a public HTTPS link to an audio file you have permission to stream. Save offline only if downloading is also permitted. No YouTube, soundtrack-site or subscription-service extraction.'),\n            h(DFL.TextField,{label:'Track title',value:title,onChange:e=>setTitle(e.target.value),disabled:busy}),\n            h(DFL.TextField,{label:'Direct HTTPS audio URL',value:url,onChange:e=>setUrl(e.target.value),disabled:busy,placeholder:'https://your-domain.com/music/theme.ogg'}),\n            h(PremiumSwitchField,{label:'I have permission for the action I select',checked:consent,onChange:setConsent}),\n            h(DFL.DialogButton,{disabled:busy||!consent||!title.trim()||!gtm468ValidateLink(url),onClick:()=>void save(false)},'Assign stream (no download)'),\n            h(DFL.DialogButton,{disabled:busy||!consent||!title.trim()||!gtm468ValidateLink(url),onClick:()=>void save(true)},'Assign and save offline'),\n            h(DFL.DialogButton,{disabled:busy,onClick:()=>closeModal?.()},'Cancel'),\n            h('div',{role:'status'},status)));\n}\nfunction Gtm468DirectMenu({appId}) {\n    return window.SP_REACT.createElement(DFL.MenuItem,{key:'gtm468-direct',onSelected:()=>DFL.showModal(window.SP_REACT.createElement(Gtm468DirectModal,{appId}))},'Add direct soundtrack...');\n}\n\nfunction ChangeMusicButton({ appId }) {"
  ],
  [
    "        visible.contextMenuShowMusic !== false ? window.SP_REACT.createElement(ChangeMusicButton, { key: \"game-theme-music-change-music\", appId: appid }) : null,",
    "        visible.contextMenuShowMusic !== false ? window.SP_REACT.createElement(ChangeMusicButton, { key: \"game-theme-music-change-music\", appId: appid }) : null,\n        visible.contextMenuShowMusic !== false ? window.SP_REACT.createElement(Gtm468DirectMenu,{key:\"gtm468-direct\",appId:appid}) : null,"
  ]
]
PY_EDITS = [
  [
    "import hashlib\n",
    "import hashlib\nimport ipaddress\n"
  ],
  [
    "class Plugin:\n",
    "GTM468_PREFIX = \"gtmremote:\"\nGTM468_BLOCKED = (\"youtube.com\", \"youtu.be\", \"googlevideo.com\", \"khinsider.com\", \"spotify.com\", \"soundcloud.com\", \"apple.com\", \"deezer.com\", \"tidal.com\", \"amazonmusic.com\")\nGTM468_MAX_BYTES = 64 * 1024**2\n\ndef gtm468_validate(url, media_id):\n    if not isinstance(url, str) or len(url) > 2000 or not isinstance(media_id, str):\n        raise ValueError(\"Invalid direct audio link\")\n    p = urllib.parse.urlsplit(url)\n    host = (p.hostname or \"\").lower().rstrip(\".\")\n    if (p.scheme != \"https\" or p.username or p.password or p.query or p.fragment or p.port or\n        not re.fullmatch(r\"[a-z0-9-]+(?:\\.[a-z0-9-]+)+\", host) or\n        re.fullmatch(r\"\\d+(?:\\.\\d+)+\", host) or\n        host.endswith((\".local\", \".localhost\", \".internal\", \".test\", \".invalid\", \".example\")) or\n        any(host == d or host.endswith(\".\" + d) for d in GTM468_BLOCKED) or\n        not re.search(r\"\\.(mp3|m4a|ogg|opus|wav|flac|aac|webm)$\", p.path, re.I) or\n        not media_id.startswith(GTM468_PREFIX) or\n        urllib.parse.unquote(media_id[len(GTM468_PREFIX):]) != url):\n        raise ValueError(\"Only authorized public HTTPS audio-file links are supported\")\n    return url\n\nclass Gtm468PublicResolver(aiohttp.abc.AbstractResolver):\n    def __init__(self):\n        self.delegate = aiohttp.resolver.DefaultResolver()\n    async def resolve(self, host, port=0, family=0):\n        records = await self.delegate.resolve(host, port, family)\n        if not records:\n            raise OSError(\"No public address\")\n        for record in records:\n            address = ipaddress.ip_address(record[\"host\"])\n            if not address.is_global or address.is_multicast:\n                raise OSError(\"Private or non-global address rejected\")\n        return records\n    async def close(self):\n        await self.delegate.close()\n\ndef gtm468_session(timeout):\n    return aiohttp.ClientSession(timeout=timeout, connector=aiohttp.TCPConnector(resolver=Gtm468PublicResolver(), use_dns_cache=False), cookie_jar=aiohttp.DummyCookieJar())\n\ndef gtm468_audio_type(response):\n    mime = response.headers.get(\"Content-Type\", \"\").split(\";\",1)[0].strip().lower()\n    return mime.startswith(\"audio/\") or mime in (\"application/ogg\", \"video/webm\", \"video/mp4\")\n\nclass Plugin:\n"
  ],
  [
    "        timeout = aiohttp.ClientTimeout(total=None, connect=10, sock_read=45)\n        try:\n            async with aiohttp.ClientSession(timeout=timeout) as session:\n                async with session.get(url, headers=headers, ssl=self.ssl_context, allow_redirects=True) as upstream:\n                    if upstream.status >= 400:",
    "        direct = str(entry.get(\"provider\") or \"\") == \"authorized_direct\"\n        if direct:\n            gtm468_validate(url, str(entry.get(\"media_id\") or \"\"))\n            headers = {\"User-Agent\": \"GameThemeMusic/4.6.8\", \"Accept\": \"audio/*\"}\n            if range_header:\n                headers[\"Range\"] = range_header\n        timeout = aiohttp.ClientTimeout(total=None, connect=10, sock_read=45)\n        try:\n            async with (gtm468_session(timeout) if direct else aiohttp.ClientSession(timeout=timeout)) as session:\n                async with session.get(url, headers=headers, ssl=self.ssl_context, allow_redirects=not direct) as upstream:\n                    if direct and (upstream.status not in (200, 206) or not gtm468_audio_type(upstream)):\n                        raise web.HTTPBadGateway(text=\"Direct source must return audio without redirects\")\n                    if upstream.status >= 400:"
  ],
  [
    "        clean = str(url or \"\").strip()\n        if not clean:\n            return None\n        if clean.startswith((\"http://127.0.0.1:\", \"data:\", \"blob:\")):",
    "        clean = str(url or \"\").strip()\n        if str(media_id).startswith(GTM468_PREFIX) or provider == \"authorized_direct\":\n            gtm468_validate(clean, media_id)\n            provider = \"authorized_direct\"\n        if not clean:\n            return None\n        if clean.startswith((\"http://127.0.0.1:\", \"data:\", \"blob:\")):"
  ],
  [
    "        if not media_id or not url or url.startswith(\"data:\"):\n            return False",
    "        if str(media_id).startswith(GTM468_PREFIX) or provider == \"authorized_direct\":\n            return False  # Never automatically save direct-link streams.\n        if not media_id or not url or url.startswith(\"data:\"):\n            return False"
  ],
  [
    "    async def download_url(self, url: str, media_id: str, title: str = '', provider: str = 'khinsider', progress_job_id: str = ''):\n        if url.startswith(\"data:\"):",
    "    async def download_authorized_audio(self, url: str, media_id: str, title: str):\n        gtm468_validate(url, media_id)\n        return await self.download_url(url, media_id, title[:160], 'authorized_direct')\n\n    async def download_url(self, url: str, media_id: str, title: str = '', provider: str = 'khinsider', progress_job_id: str = ''):\n        direct = str(media_id).startswith(GTM468_PREFIX) or provider == 'authorized_direct'\n        if direct:\n            gtm468_validate(url, media_id)\n            provider = 'authorized_direct'\n        limit = GTM468_MAX_BYTES if direct else MAX_AUDIO_BYTES\n        if url.startswith(\"data:\"):"
  ],
  [
    "                async with aiohttp.ClientSession(timeout=timeout) as session:\n                    async with session.get(\n                        url, headers=headers, ssl=self.ssl_context\n                    ) as response:\n                        response.raise_for_status()",
    "                if direct:\n                    headers = {\"User-Agent\": \"GameThemeMusic/4.6.8\", \"Accept\": \"audio/*\"}\n                async with (gtm468_session(timeout) if direct else aiohttp.ClientSession(timeout=timeout)) as session:\n                    async with session.get(\n                        url, headers=headers, ssl=self.ssl_context, allow_redirects=not direct\n                    ) as response:\n                        if direct and (response.status != 200 or not gtm468_audio_type(response)):\n                            raise ValueError(\"Direct source must return audio without redirects\")\n                        response.raise_for_status()"
  ],
  [
    "                        if length > MAX_AUDIO_BYTES:\n                            raise ValueError(\n                                \"Remote audio exceeds the 2 GB limit\"\n                            )",
    "                        if length > limit:\n                            raise ValueError(\"Remote audio exceeds the download limit\")"
  ],
  [
    "                                if written > MAX_AUDIO_BYTES:\n                                    raise ValueError(\n                                        \"Remote audio exceeds the 2 GB limit\"\n                                    )",
    "                                if written > limit:\n                                    raise ValueError(\"Remote audio exceeds the download limit\")"
  ],
  [
    "PLUGIN_VERSION = getattr(decky, \"DECKY_PLUGIN_VERSION\", \"4.6.7\")",
    "PLUGIN_VERSION = getattr(decky, \"DECKY_PLUGIN_VERSION\", \"4.6.8\")"
  ]
]
def patch(data, edits):
    for old, new in edits:
        if data.count(old) != 1:
            raise ValueError("Patch anchor mismatch: " + old[:100])
        data = data.replace(old, new, 1)
    return data

def build(baseline, output):
    baseline, output = pathlib.Path(baseline), pathlib.Path(output)
    if output.exists(): raise FileExistsError(output)
    if hashlib.sha256(baseline.read_bytes()).hexdigest() != BASE:
        raise ValueError("Wrong 4.6.7 installer: checksum does not match the official release")
    with zipfile.ZipFile(baseline) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or z.testzip(): raise ValueError("Invalid baseline ZIP")
        def path(suffix):
            matches = [n for n in names if n == suffix or n.endswith("/" + suffix)]
            if len(matches) != 1: raise ValueError("Missing/ambiguous " + suffix)
            return matches[0]
        js, py = path("dist/index.js"), path("main.py")
        replacements = {js: patch(z.read(js).decode(), JS_EDITS).encode(), py: patch(z.read(py).decode(), PY_EDITS).encode()}
        compile(replacements[py], py, "exec")
        if not shutil.which("node"): raise RuntimeError("Install Node.js to perform the required frontend syntax check")
        with tempfile.TemporaryDirectory() as td:
            f = pathlib.Path(td)/"index.mjs"
            f.write_bytes(replacements[js])
            subprocess.run(["node","--check",str(f)],check=True)
        for suffix in ("plugin.json","package.json"):
            name = path(suffix)
            manifest = json.loads(z.read(name))
            if manifest["version"] != "4.6.7": raise ValueError("Wrong version")
            manifest["version"] = "4.6.8"
            manifest["description"] = "GTM 4.6.8 experimental authorized direct-link hybrid playback"
            if "publish" in manifest: manifest["publish"]["description"] = manifest["description"]
            replacements[name] = (json.dumps(manifest,indent=2)+"\n").encode()
        with tempfile.NamedTemporaryFile(dir=output.parent,delete=False,suffix=".zip") as t: tmp = pathlib.Path(t.name)
        try:
            with zipfile.ZipFile(tmp,"w") as out:
                for info in z.infolist():
                    data = replacements[info.filename] if info.filename in replacements else z.read(info.filename)
                    out.writestr(copy.copy(info), data)
            with zipfile.ZipFile(tmp) as check:
                if check.testzip() or check.namelist() != names: raise ValueError("Output verification failed")
                for name in names:
                    expected = replacements[name] if name in replacements else z.read(name)
                    if check.read(name) != expected: raise ValueError("Unexpected modification: "+name)
            if output.exists(): raise FileExistsError(output)
            os.replace(tmp,output)
        finally: tmp.unlink(missing_ok=True)
    print("Experimental installer:",output)
    print("SHA256:",hashlib.sha256(output.read_bytes()).hexdigest())

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("baseline")
    p.add_argument("output")
    a=p.parse_args()
    build(a.baseline,a.output)
