// Nuxel Home - App Registry (A63 revision 5)
// Defines the default app list with metadata.
//
// SINGLE SOURCE OF TRUTH (briq-02d): the registry below is what both the handset
// and the UTM VM must serve.  The phone's copy had drifted (missing Terminal,
// stale status-bar/manifest), so this revision carries a machine-readable
// REGISTRY_VERSION that the launcher publishes on its evidence channel and that
// tools/s10plus/a33/tests/launcher-registry-test.js asserts ("org.nuxel.Terminal"
// and "nuxel-settings" present, every PWA served under /pwa/nuxel-apps/).
const NUXEL_REGISTRY_VERSION = 25;

const NUXEL_APPS = {
    // Native shell apps
    'nuxel-dialer': {
        id: 'nuxel-dialer',
        name: 'Phone',
        icon: '📞',
        color: '#4CAF50',
        category: 'communication',
        type: 'native',
        url: 'nuxel-dialer://',
        nativeAppId: 'org.nuxel.Dialer',
        native_binary: '/usr/bin/nuxel-dialer',
        description: 'Make phone calls',
        capabilities: ['call:initiate', 'call:end', 'call:status', 'contacts:read'],
        docked: true,
    },
    'nuxel-messages': {
        id: 'nuxel-messages',
        name: 'Messages',
        icon: '💬',
        color: '#2196F3',
        category: 'communication',
        type: 'native',
        url: 'nuxel-messages://',
        nativeAppId: 'org.nuxel.Messages',
        native_binary: '/usr/bin/nuxel-messages',
        description: 'Send and receive SMS',
        capabilities: ['sms:send', 'sms:receive', 'contacts:read'],
        docked: true,
    },
    'nuxel-contacts': {
        id: 'nuxel-contacts',
        name: 'Contacts',
        icon: '👤',
        color: '#9C27B0',
        category: 'communication',
        type: 'native',
        url: 'nuxel-contacts://',
        nativeAppId: 'org.nuxel.Contacts',
        native_binary: '/usr/bin/nuxel-contacts',
        description: 'Manage your contacts',
        capabilities: ['contacts:read', 'contacts:write'],
        docked: true,
    },

    // PWA apps
    'org.nuxel.Clipper': {
        id: 'org.nuxel.Clipper',
        name: 'Clipper',
        icon: '📋',
        color: '#00BCD4',
        category: 'tools',
        type: 'pwa',
        url: '/pwa/nuxel-apps/clipper/index.html',
        description: 'Clipboard history and quick copy manager',
        capabilities: ['clipboard:read', 'clipboard:write'],
        docked: false,
    },
    'org.nuxel.Mail': {
        id: 'org.nuxel.Mail',
        name: 'Mail',
        icon: '✉️',
        color: '#FF9800',
        category: 'productivity',
        type: 'pwa',
        url: '/pwa/nuxel-apps/mail/index.html',
        description: 'Email client',
        capabilities: ['notifications:send', 'notifications:receive'],
        docked: false,
    },
    'org.nuxel.Calendar': {
        id: 'org.nuxel.Calendar',
        name: 'Calendar',
        icon: '📅',
        color: '#E91E63',
        category: 'productivity',
        type: 'pwa',
        url: '/pwa/nuxel-apps/calendar/index.html',
        description: 'Calendar and events',
        capabilities: ['notifications:send'],
        docked: false,
    },
    'org.nuxel.Browser': {
        id: 'org.nuxel.Browser', name: 'Browser', icon: '🌐', color: '#297ad7',
        category: 'tools', type: 'native',
        url: '/pwa/nuxel-apps/browser/index.html',
        nativeAppId: 'org.nuxel.BrowserNative',
        native_binary: '/usr/lib/nuxel/nuxel-browser-native/nuxel_browser_native.py',
        description: 'Nuxel Browser — real top-level WebKitGTK browser (HTTPS)',
        capabilities: ['network:outbound', 'storage:persistent'], docked: false,
    },
    'org.nuxel.Notes': {
        id: 'org.nuxel.Notes',
        name: 'Notes',
        icon: '📝',
        color: '#607D8B',
        category: 'productivity',
        type: 'pwa',
        url: '/pwa/nuxel-apps/notes/index.html',
        description: 'Take notes',
        capabilities: [],
        docked: false,
    },
    'org.nuxel.Files': {
        id: 'org.nuxel.Files',
        name: 'Files',
        icon: '📁',
        color: '#3F51B5',
        category: 'tools',
        type: 'pwa',
        url: '/pwa/nuxel-apps/files/index.html',
        description: 'File browser',
        capabilities: [],
        docked: false,
    },
    'nuxel-camera': {
        id: 'nuxel-camera',
        name: 'Camera',
        icon: '📷',
        color: '#795548',
        category: 'media',
        type: 'native',
        url: 'nuxel-camera://',
        nativeAppId: 'org.nuxel.CameraNative',
        native_binary: '/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py',
        description: 'Nuxel Camera — honest hardware status + capture',
        capabilities: ['camera:capture', 'camera:preview', 'microphone'],
        docked: false,
    },
    'org.nuxel.CameraPWA': {
        id: 'org.nuxel.CameraPWA', name: 'Camera Web', icon: '📷', color: '#795548',
        category: 'media', type: 'pwa',
        url: '/pwa/nuxel-apps/camera-gallery/index.html',
        description: 'Camera preview and photos in the Nuxel web application host',
        capabilities: ['camera:capture', 'camera:preview', 'microphone'], docked: false,
    },

    // System apps
    'nuxel-settings': {
        id: 'nuxel-settings',
        name: 'Settings',
        icon: '⚙️',
        color: '#78909C',
        category: 'system',
        // A32: the native GTK4 placeholder (nuxel-settings://) has no implementation
        // on the handset OR in the VM, so the authoritative Settings surface is the
        // Nuxel Settings PWA under the same registry id: Display (status bar /
        // camera cutout safe zones, screen on/off), Sound (real ALSA volume),
        // Buttons & Gestures (Power/Bixby remapping) and Developer status.
        type: 'pwa',
        url: '/pwa/nuxel-apps/settings/index.html',
        description: 'System settings',
        capabilities: [],
        docked: false,
    },
    // PWNAGE-103000: Edge FX is the installable control surface for Edge
    // Lighting (eight effects, Wave default) and the Edge panel entry.  It is
    // an ordinary canonical PWA: uninstall/reinstall go through the apps RPC.
    'nuxel-edge-fx': {
        id: 'nuxel-edge-fx',
        name: 'Edge FX',
        icon: '✨',
        color: '#63F0BD',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/edge-fx/index.html',
        description: 'Edge lighting effects, Edge panel and uninstall/reinstall',
        capabilities: [],
        docked: false,
    },
    'org.nuxel.Firewall': {
        id: 'org.nuxel.Firewall',
        name: 'Firewall',
        icon: '🛡️',
        color: '#3ea6ff',
        category: 'security',
        type: 'pwa',
        url: '/pwa/nuxel-apps/firewall/index.html',
        description: 'Firewall control center',
        capabilities: ['system:inspect', 'network:manage'],
        docked: false,
    },
    'org.nuxel.Permissions': {
        id: 'org.nuxel.Permissions',
        name: 'Permissions',
        icon: '🔐',
        color: '#4caf50',
        category: 'security',
        type: 'pwa',
        url: '/pwa/nuxel-apps/permissions/index.html',
        description: 'Permission manager (same policy service as Settings)',
        capabilities: ['system:inspect'],
        docked: false,
    },
    'org.nuxel.NetworkManager': {
        id: 'org.nuxel.NetworkManager',
        name: 'Network Manager',
        icon: '🌐',
        color: '#2F9EE8',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/network-manager/index.html',
        description: 'Owner wrapper around the working NetworkManager Wi-Fi connector, plus private DNS, VPN and ZeroTier controls',
        capabilities: ['network:manage'],
        docked: false,
    },
    'org.nuxel.Terminal': {
        id: 'org.nuxel.Terminal',
        name: 'Terminal',
        icon: '🖥️',
        color: '#263238',
        category: 'system',
        // A32: the Nuxel Terminal — a real PTY (/bin/sh through the launcher host),
        // one instance only.  The Bixby button opens this by default (mission 13).
        type: 'pwa',
        url: '/pwa/nuxel-apps/terminal/index.html',
        description: 'Nuxel shell console',
        capabilities: [],
        docked: true,
    },
    // NUXEL-28000 Tri-Link: three distinct Applications entries.  They stay
    // visible even when a transport is unavailable; the app itself reports the
    // truthful state.  Each entry has its own icon and its own handler page.
    'org.nuxel.LiveConsole': {
        id: 'org.nuxel.LiveConsole',
        name: 'Serial Live Console',
        icon: '📟',
        color: '#37474F',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/console/index.html',
        description: 'USB CDC-ACM recovery console (exclusive serial owner)',
        capabilities: [],
        docked: false,
        consoleTransport: 'serial',
    },
    'org.nuxel.USBSSHConsole': {
        id: 'org.nuxel.USBSSHConsole',
        name: 'USB SSH Console',
        icon: '🔌',
        color: '#6D4C41',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/console-usb/index.html',
        description: 'SSH over the USB network gadget (honest kernel blocker state)',
        capabilities: [],
        docked: false,
        consoleTransport: 'usb',
    },
    'org.nuxel.WiFiSSHConsole': {
        id: 'org.nuxel.WiFiSSHConsole',
        name: 'Wi-Fi SSH Console',
        icon: '📶',
        color: '#0288D1',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/console-wifi/index.html',
        description: 'Key-only SSH over the phone Wi-Fi address',
        capabilities: [],
        docked: false,
        consoleTransport: 'wifi',
    },
    // PWNAGE-47000 GUI Tri-Link: three graphical remote-access entries.  They
    // are separate from the serial/SSH console entries and never auto-start.
    'org.nuxel.RemoteDesktopXRDP': {
        id: 'org.nuxel.RemoteDesktopXRDP',
        name: 'XRDP Remote Desktop',
        icon: '🖥️',
        color: '#5db7ff',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/remote-xrdp/index.html',
        description: 'Separate authenticated RDP/TLS X11 session (Wi-Fi preferred)',
        capabilities: [], docked: false, remoteService: 'xrdp',
    },
    'org.nuxel.RemoteDesktopVNC': {
        id: 'org.nuxel.RemoteDesktopVNC',
        name: 'VNC Screen Sharing',
        icon: '🖵',
        color: '#48d597',
        category: 'system',
        type: 'pwa',
        url: '/pwa/nuxel-apps/remote-vnc/index.html',
        description: 'Share the actual Phoc/Wayland screen (Wi-Fi preferred)',
        capabilities: [], docked: false, remoteService: 'vnc',
    },
    // A59: user-facing apps authored in pwa/nuxel-apps but previously missing
    // from the launcher. Each resolves to a real index.html + manifest.json.
    'org.nuxel.Calculator': {
        id: 'org.nuxel.Calculator', name: 'Calculator', icon: '🧮', color: '#009688',
        category: 'tools', type: 'pwa',
        url: '/pwa/nuxel-apps/calculator/index.html',
        description: 'Calculator', capabilities: [], docked: false,
    },
    'org.nuxel.Clock': {
        id: 'org.nuxel.Clock', name: 'Clock', icon: '⏰', color: '#455A64',
        category: 'tools', type: 'pwa',
        url: '/pwa/nuxel-apps/clock/index.html',
        description: 'Clock, alarms and timers',
        capabilities: ['notifications:send', 'storage:persistent'], docked: false,
    },
    'org.nuxel.Photos': {
        id: 'org.nuxel.Photos', name: 'Gallery', icon: '🖼️', color: '#F06292',
        category: 'media', type: 'pwa',
        url: '/pwa/nuxel-apps/photos/index.html',
        description: 'Browse photos and videos', capabilities: ['storage:persistent'], docked: false,
    },
    'org.nuxel.Weather': {
        id: 'org.nuxel.Weather', name: 'Weather', icon: '⛅', color: '#29B6F6',
        category: 'tools', type: 'pwa',
        url: '/pwa/nuxel-apps/weather/index.html',
        description: 'Weather forecast',
        capabilities: ['storage:persistent', 'network:outbound'], docked: false,
    },
    'org.nuxel.Maps': {
        id: 'org.nuxel.Maps', name: 'Maps', icon: '🗺️', color: '#7CB342',
        category: 'tools', type: 'pwa',
        url: '/pwa/nuxel-apps/maps/index.html',
        description: 'Maps and navigation',
        capabilities: ['location:read', 'storage:persistent', 'network:outbound'], docked: false,
    },
    'org.nuxel.Nuxtore': {
        id: 'org.nuxel.Nuxtore', name: 'NuxTore', icon: '🛍️', color: '#FF7043',
        category: 'tools', type: 'pwa',
        url: '/pwa/nuxel-apps/nuxtore/index.html',
        description: 'Nuxel app catalog',
        capabilities: ['catalog:read', 'catalog:install', 'catalog:remove'], docked: false,
    },
    'org.nuxel.Recorder': {
        id: 'org.nuxel.Recorder', name: 'Recorder', icon: '🎙️', color: '#D32F2F',
        category: 'media', type: 'pwa',
        url: '/pwa/nuxel-apps/recorder/index.html',
        description: 'Voice recorder', capabilities: ['storage:persistent'], docked: false,
    },
    'org.nuxel.Doom': {
        id: 'org.nuxel.Doom', name: 'Nuxel Doom', icon: '🎮', color: '#ff7a2f',
        category: 'games', type: 'pwa',
        url: '/pwa/nuxel-apps/doom/index.html',
        description: 'Chocolate Doom WebAssembly — Freedoom and imported WADs',
        capabilities: [], docked: false,
    },
    'org.nuxel.SnekByte': {
        id: 'org.nuxel.SnekByte', name: 'SnekByte', icon: '🐍', color: '#66BB6A',
        category: 'games', type: 'pwa',
        url: '/pwa/nuxel-apps/snekbyte/index.html',
        description: 'SnekByte — Nuxel Arcade',
        capabilities: ['input:keyboard', 'input:touch'], docked: false,
    },

    // PWNAGE-43000: real Flatpak applications and lightweight native tools.
    // Each entry has a launchable executable plus its real desktop/icon source.
    'org.mozilla.firefox': {
        id: 'org.mozilla.firefox', name: 'Firefox', icon: '🦊', color: '#ff7139',
        category: 'tools', type: 'native',
        url: 'org.mozilla.firefox://',
        native_binary: '/usr/bin/firefox',
        description: 'Firefox (Flatpak aarch64; unprivileged Bubblewrap sandbox)',
        capabilities: ['network:outbound', 'storage:persistent'], docked: false,
    },
    'org.videolan.VLC': {
        id: 'org.videolan.VLC', name: 'VLC', icon: '🎬', color: '#ff8800',
        category: 'media', type: 'native',
        url: 'org.videolan.VLC://',
        native_binary: '/usr/lib/nuxel/nuxel-vlc-fallback',
        description: 'VLC (Flatpak aarch64; KDE runtime)',
        capabilities: ['storage:persistent', 'audio:output'], docked: false,
    },
    'org.signal.Signal': {
        id: 'org.signal.Signal', name: 'Signal', icon: '💬', color: '#3a76f0',
        category: 'communication', type: 'native',
        url: 'org.signal.Signal://',
        native_binary: '/usr/lib/nuxel/nuxel-flatpak-signal',
        description: 'Signal Desktop (Flatpak aarch64; unprivileged Bubblewrap sandbox)',
        capabilities: ['network:outbound', 'storage:persistent'], docked: false,
    },
    'com.stremio.Stremio': {
        id: 'com.stremio.Stremio', name: 'Stremio', icon: '🍿', color: '#7b5cff',
        category: 'media', type: 'native',
        url: 'com.stremio.Stremio://',
        native_binary: '/usr/lib/nuxel/nuxel-flatpak-stremio',
        description: 'Stremio (Flatpak aarch64; GNOME runtime)',
        capabilities: ['network:outbound', 'storage:persistent'], docked: false,
    },
    'org.gnome.FileRoller': {
        id: 'org.gnome.FileRoller', name: 'Archive Manager', icon: '🗜️', color: '#d6a45c',
        category: 'tools', type: 'native',
        url: 'org.gnome.FileRoller://',
        native_binary: '/usr/bin/file-roller',
        description: 'Archive manager (Fedora aarch64 RPM)',
        capabilities: ['storage:persistent'], docked: false,
    },
    'org.gnome.Loupe': {
        id: 'org.gnome.Loupe', name: 'Image Viewer', icon: '🖼️', color: '#4a90e2',
        category: 'media', type: 'native',
        url: 'org.gnome.Loupe://',
        native_binary: '/usr/bin/loupe',
        description: 'GNOME Loupe image viewer (Fedora aarch64 RPM)',
        capabilities: ['storage:persistent'], docked: false,
    },
    'org.gnome.Papers': {
        id: 'org.gnome.Papers', name: 'Document Viewer', icon: '📄', color: '#e05d5d',
        category: 'productivity', type: 'native',
        url: 'org.gnome.Papers://',
        native_binary: '/usr/bin/papers',
        description: 'GNOME Papers PDF/document viewer (Fedora aarch64 RPM)',
        capabilities: ['storage:persistent'], docked: false,
    },
    'org.nuxel.PerformanceCenter': {
        id: 'org.nuxel.PerformanceCenter',
        name: 'Nuxel Performance Center', icon: '📊', color: '#58e3f5',
        category: 'system',
        type: 'native',
        url: 'org.nuxel.PerformanceCenter://',
        native_binary: '/usr/bin/nuxel-performance-center',
        description: 'Read-only on-demand performance snapshots',
        capabilities: [], docked: false,
    },
    'org.gnome.SystemMonitor': {
        id: 'org.gnome.SystemMonitor', name: 'System Monitor', icon: '📈', color: '#4caf50',
        category: 'system', type: 'native',
        url: 'org.gnome.SystemMonitor://',
        native_binary: '/usr/bin/gnome-system-monitor',
        description: 'Live CPU/memory/process monitor (Fedora aarch64 RPM)',
        capabilities: [], docked: false,
    },
    // PWNAGE-45000: shipped local catalog apps and the native Software center.
    'org.nuxel.Media': {
        id: 'org.nuxel.Media', name: 'Media Player', icon: '🎬', color: '#e05d5d',
        category: 'media', type: 'pwa', url: '/pwa/nuxel-apps/media/index.html',
        description: 'Local audio/video playback through PipeWire/ALSA',
        capabilities: ['audio:playback', 'media:library'], docked: false,
    },
    'org.nuxel.Downloader': {
        id: 'org.nuxel.Downloader', name: 'Media Downloader', icon: '⬇️', color: '#4a90e2',
        category: 'media', type: 'pwa', url: '/pwa/nuxel-apps/downloader/index.html',
        description: 'Bounded download queue with checksums',
        capabilities: ['download:queue'], docked: false,
    },
    'org.nuxel.Authenticator': {
        id: 'org.nuxel.Authenticator', name: 'Authenticator', icon: '🔐', color: '#7e57c2',
        category: 'security', type: 'pwa', url: '/pwa/nuxel-apps/authenticator/index.html',
        description: 'Encrypted on-device TOTP authenticator',
        capabilities: ['storage:encrypted', 'secrets:authenticator-unlock'], docked: false,
    },
    'org.nuxel.Vault': {
        id: 'org.nuxel.Vault', name: 'Vault', icon: '🔑', color: '#0b3b46',
        category: 'security', type: 'pwa', url: '/pwa/nuxel-apps/vault/index.html',
        description: 'On-device keyring-backed password manager and secure notes',
        capabilities: ['secrets:manage'], docked: false,
    },
    'org.nuxel.Cleanup': {
        id: 'org.nuxel.Cleanup', name: 'Safe Cleanup', icon: '🧹', color: '#26a69a',
        category: 'tools', type: 'pwa', url: '/pwa/nuxel-apps/cleanup/index.html',
        description: 'Preview-then-delete allowlisted cache cleanup',
        capabilities: ['storage:cleanup'], docked: false,
    },
    'org.nuxel.DevMgmt': {
        id: 'org.nuxel.DevMgmt', name: 'DevMgmt', icon: '🛠️', color: '#00695c',
        category: 'tools', type: 'pwa', url: '/pwa/nuxel-apps/devmgmt/index.html',
        description: 'Read-only device and peripheral inspection',
        capabilities: ['system:inspect'], docked: false,
    },
    'org.nuxel.PenguInterface': {
        id: 'org.nuxel.PenguInterface', name: 'PenguInterface', icon: '🐧', color: '#3f51b5',
        category: 'system', type: 'pwa', url: '/pwa/nuxel-apps/penguinterface/index.html',
        description: 'Validated per-device compatibility profiles',
        capabilities: ['system:inspect'], docked: false,
    },
    'org.nuxel.PenGuru': {
        id: 'org.nuxel.PenGuru', name: 'PenGuru Squad', icon: '🐧', color: '#236e69',
        category: 'productivity', type: 'pwa', url: '/pwa/nuxel-apps/penguru/index.html',
        iconAsset: '/assets/nuxel-penguru-squad.png',
        description: 'Local ChatBird, CodeBird and Squad assistants',
        capabilities: ['system:inspect'], docked: false,
    },
    'org.nuxel.Amp': {
        id: 'org.nuxel.Amp', name: 'Nuxel Amp', icon: '🎵', color: '#00E5FF',
        category: 'media', type: 'native',
        url: 'org.nuxel.Amp://',
        native_binary: '/usr/bin/nuxel-amp',
        description: 'Classic cyan native music player',
        capabilities: [], docked: false,
    },
    'org.nuxel.BookPlayer': {
        id: 'org.nuxel.BookPlayer', name: 'Nuxel Book Player', icon: '📚', color: '#00DFF7',
        category: 'media', type: 'native',
        url: 'org.nuxel.BookPlayer://',
        native_binary: '/usr/libexec/nuxel/nuxel-bookplayer-supervise',
        description: 'Native offline audiobook player with per-book resume',
        capabilities: ['audio:playback'], docked: false,
    },
    'org.gnome.Software': {
        id: 'org.gnome.Software', name: 'Software', icon: '🛍️', color: '#2ec27e',
        category: 'system', type: 'native', url: 'org.gnome.Software://',
        native_binary: '/usr/lib/nuxel/nuxel-software',
        description: 'Fedora RPM and Flathub software center (PackageKit/DNF + Flatpak)',
        capabilities: [], docked: false,
    },
};

// Launcher artwork is intentionally separate from the canonical app registry:
// native consumers still receive their stable textual icon field while Home
// renders the supplied PNG pack everywhere an app is shown.
const NUXEL_APP_ICON_ASSETS = {
    'org.nuxel.PerformanceCenter': '/assets/app-icons/128/nuxel-performance-center-appicon.png?v=appicons01',
    'nuxel-camera': '/assets/app-icons/128/nuxel-camera-appicon.png?v=appicons01',
    'nuxel-contacts': '/assets/app-icons/128/nuxel-contacts-appicon.png?v=appicons01',
    'nuxel-dialer': '/assets/app-icons/nuxel-phone-appicon.png?v=appicons02',
    'nuxel-edge-fx': '/assets/app-icons/128/nuxel-edge-fx-appicon.png?v=appicons01',
    'nuxel-messages': '/assets/app-icons/128/nuxel-messages-appicon.png?v=appicons01',
    'nuxel-settings': '/assets/app-icons/128/nuxel-settings-appicon.png?v=appicons01',
    'org.nuxel.Amp': '/assets/app-icons/nuxel-amp-applogo.png?v=appicons01',
    'org.nuxel.BookPlayer': '/assets/app-icons/nuxel-bookplayer-applogo.png?v=appicons01',
    'org.nuxel.Authenticator': '/assets/app-icons/128/nuxel-authenticator-appicon.png?v=appicons01',
    'org.nuxel.Browser': '/assets/app-icons/128/nuxel-browser-appicon.png?v=appicons01',
    'org.nuxel.Calculator': '/assets/app-icons/128/nuxel-calculator-appicon.png?v=appicons01',
    'org.nuxel.Calendar': '/assets/app-icons/128/nuxel-calendar-appicon.png?v=appicons01',
    'org.nuxel.Cleanup': '/assets/app-icons/128/nuxel-safe-cleanup-appicon.png?v=appicons01',
    'org.nuxel.Clipper': '/assets/app-icons/128/nuxel-clipper-appicon.png?v=appicons01',
    'org.nuxel.Clock': '/assets/app-icons/128/nuxel-clock-appicon.png?v=appicons01',
    'org.nuxel.DevMgmt': '/assets/app-icons/128/nuxel-device-manager-appicon.png?v=appicons01',
    'org.nuxel.Doom': '/assets/app-icons/128/nuxel-doom-appicon.png?v=appicons01',
    'org.nuxel.Files': '/assets/app-icons/128/nuxel-files-appicon.png?v=appicons01',
    'org.nuxel.Firewall': '/assets/app-icons/128/nuxel-firewall-appicon.png?v=appicons01',
    'org.nuxel.LiveConsole': '/assets/app-icons/128/nuxel-serial-console-appicon.png?v=appicons01',
    'org.nuxel.Mail': '/assets/app-icons/128/nuxel-mail-appicon.png?v=appicons01',
    'org.nuxel.Maps': '/assets/app-icons/128/nuxel-maps-appicon.png?v=appicons01',
    'org.nuxel.Media': '/assets/app-icons/128/nuxel-media-player-appicon.png?v=appicons01',
    'org.nuxel.NetworkManager': '/assets/app-icons/128/nuxel-network-manager-appicon.png?v=appicons01',
    'org.nuxel.Notes': '/assets/app-icons/128/nuxel-notes-appicon.png?v=appicons01',
    'org.nuxel.Nuxtore': '/assets/app-icons/128/nuxel-nuxtore-appicon.png?v=appicons01',
    'org.nuxel.Permissions': '/assets/app-icons/128/nuxel-permissions-appicon.png?v=appicons01',
    'org.nuxel.Photos': '/assets/app-icons/128/nuxel-gallery-appicon.png?v=appicons01',
    'org.nuxel.Recorder': '/assets/app-icons/128/nuxel-recorder-appicon.png?v=appicons01',
    'org.nuxel.RemoteDesktopVNC': '/assets/app-icons/128/nuxel-vnc-remote-gui-appicon.png?v=appicons01',
    'org.nuxel.RemoteDesktopXRDP': '/assets/app-icons/128/nuxel-xrdp-remote-gui-appicon.png?v=appicons01',
    'org.nuxel.Terminal': '/assets/app-icons/128/nuxel-terminal-appicon.png?v=appicons01',
    'org.nuxel.USBSSHConsole': '/assets/app-icons/128/nuxel-usb-ssh-appicon.png?v=appicons01',
    'org.nuxel.Vault': '/assets/app-icons/128/nuxel-vault-appicon.png?v=appicons01',
    'org.nuxel.Weather': '/assets/app-icons/128/nuxel-weather-appicon.png?v=appicons01',
    'org.nuxel.WiFiSSHConsole': '/assets/app-icons/128/nuxel-wifi-ssh-appicon.png?v=appicons01',
    'com.stremio.Stremio': '/assets/native-app-icons/stremio.svg?v=p50000',
    'org.gnome.FileRoller': '/assets/native-app-icons/org.gnome.FileRoller.svg?v=p50000',
    'org.gnome.Loupe': '/assets/native-app-icons/org.gnome.Loupe.svg?v=p50000',
    'org.gnome.Papers': '/assets/native-app-icons/org.gnome.Papers.svg?v=p50000',
    'org.gnome.Software': '/assets/native-app-icons/org.gnome.Software.svg?v=p50000',
    'org.gnome.SystemMonitor': '/assets/native-app-icons/org.gnome.SystemMonitor.svg?v=p50000',
    'org.mozilla.firefox': '/assets/native-app-icons/firefox.png?v=p50000',
    'org.nuxel.Downloader': '/assets/nuxel-applications-icon-pack/06-04_casting-screen.png',
    'org.nuxel.PenGuru': '/assets/nuxel-penguru-squad.png?v=a37',
    'org.nuxel.PenguInterface': '/assets/nuxel-app-penguinterface.png?v=p54000',
    'org.nuxel.SnekByte': '/assets/nuxel-applications-icon-pack/01-02_snekbyte.png?v=a63',
    'org.signal.Signal': '/assets/nuxel-applications-icon-pack/01-06_pixel-envelope.png',
    'org.videolan.VLC': '/assets/native-app-icons/vlc.png?v=p50000',
};


/* PWNAGE-90000: immutable built-in icon manifest.
   Every URL here is a repository-owned, versioned asset (the ?v= marker is the
   invalidation key).  Mutable owner artwork is deliberately NOT in this map.

   PWNAGE-93000 icon-origin policy:
     native Nuxel app   -> Nuxel artwork (this manifest / Nuxel iconAsset)
     GTK app            -> original application icon (bridge desktop resolver)
     Flatpak app        -> original application icon (flatpak export)
     PWA/browser app    -> existing intended PWA icon policy
     unknown app        -> safe glyph fallback only                      */
function nuxelIsNuxelOwned(app) {
    if (!app || app.flatpak_id) return false;
    const id = String(app.id || '');
    if (/^nuxel-/.test(id)) return true;
    if (!/^org\.nuxel\./.test(id)) return false;
    const bin = String(app.native_binary || '');
    if (bin && /\.py$/.test(bin)) return true;          // Camera/Browser helpers
    return ['native', 'pwa'].includes(String(app.type || ''));
}

function nuxelIsExternalNative(app) {
    if (!app) return false;
    if (app.flatpak_id) return true;
    if (String(app.install_source || '').startsWith('flatpak:')) return true;
    const bin = String(app.native_binary || '');
    if (bin === '/usr/bin/flatpak' || /\/flatpak$/.test(bin)) return true;
    if (nuxelIsNuxelOwned(app)) return false;
    // A system desktop entry / RPM binary is a GTK-native app, not Nuxel art.
    return String(app.type || '') === 'native' &&
        !!(app.desktop_entry || app.native_binary || /^org\.gnome\.|^org\.mozilla\.|^org\.videolan\.|^com\./.test(String(app.id || '')));
}

function nuxelIconOrigin(app) {
    if (!app) return 'unknown';
    if (nuxelIsNuxelOwned(app)) return 'nuxel';
    if (nuxelIsExternalNative(app)) {
        return app.flatpak_id || String(app.install_source || '').startsWith('flatpak:')
            ? 'flatpak' : 'gtk';
    }
    return 'pwa';
}

function nuxelOriginalIconSrc(app) {
    const id = String((app && app.id) || '');
    const candidate = String((app && app.iconAsset) || '');
    // Never feed the Nuxel decorative pack back to a GTK/Flatpak app.  The
    // bridge resolves the real desktop/flatpak icon into a stable URL.
    if (candidate && !candidate.includes('/nuxel-applications-icon-pack/')) {
        // The launcher document is served by :8000; bridge-only endpoints must
        // be absolute or WebKit requests them from the static server (404 ->
        // fallback glyph, which looked like a missing original icon).
        if (candidate.startsWith('/api/v1/')) return 'http://127.0.0.1:8080' + candidate;
        return candidate;
    }
    if (!id) return '';
    return 'http://127.0.0.1:8080/api/v1/apps/icon/' + encodeURIComponent(id);
}

function nuxelBuiltinIcon(app) {
    if (!app) return '';
    const kind = nuxelIconOrigin(app);
    if (kind === 'nuxel' || kind === 'pwa') {
        return app.iconAsset || NUXEL_APP_ICON_ASSETS[app.id] || '';
    }
    return nuxelOriginalIconSrc(app);
}

/* Render a stable image node with an immediate, correct fallback glyph.
   `opts.priority === 'visible'` is used only for the current desktop page and
   the dock; hidden drawer entries stay lazy/low priority.

   DOUBLE-ICON FIX (v0.8.5): the previous markup kept the emoji/Nuxel glyph as
   a SIBLING behind the <img>.  Whenever the image has no opaque background of
   its own (every Adwaita/Flatpak SVG icon: Archive Manager, Papers, Loupe,
   Stremio, Signal) the glyph bled through the transparent parts of the real
   icon, which looked like "a second application icon drawn behind the real
   one".  The fallback is now a CSS-only first-paint layer that is made
   impossible to paint once the real icon is decoded: the well gets
   data-icon-origin=external, the glyph is absolutely clipped away by
   launcher.css (`[data-icon-origin="external"] .nuxel-icon-fallback`), and
   the JS removes the node on load.  `opts.origin` lets callers state the
   kind up front; otherwise nuxelIconOrigin(app) decides. */
function nuxelAppIcon(app, opts) {
    const src = nuxelBuiltinIcon(app);
    const glyph = String((app && app.icon) || '📱');
    const esc = (v) => String(v == null ? '' : v).replace(/[&<>'"]/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', "'":'&#39;', '"':'&quot;' }[c]));
    const origin = (opts && opts.origin) || nuxelIconOrigin(app);
    const external = origin === 'gtk' || origin === 'flatpak';
    const originAttr = ' data-icon-origin="' + esc(origin) + '"';
    if (!src) {
        return '<span class="nuxel-icon-fallback" data-icon-state="fallback"' + originAttr + ' aria-hidden="true">' + esc(glyph) + '</span>';
    }
    const visible = !!(opts && opts.priority === 'visible');
    const name = esc((app && app.name) || 'App');
    const loading = visible ? 'eager' : 'lazy';
    const priority = visible ? 'high' : 'low';
    /* A37/PWNAGE-108000: keep first-paint glyphs, but never let one stay
     * painted behind a decoded application icon.  The inline onload handler
     * is a fast path only; attachIconFallbacks()/sweep() are the real
     * contract and launcher.css makes the glyph unpaintable for external
     * icons regardless. */
    // v0.8.5 PERF: no inline event handlers.  A drawer/Home rebuild parses
    // one HTML string per tile; inline `onload`/`onerror` attributes force the
    // WebKit parser to compile a handler for EVERY icon (≈100 tiles on the
    // All Apps drawer) on EVERY render.  The load/error contract is a single
    // delegated listener installed once (nuxelInstallIconDelegation()).
    return (external ? '' : '<span class="nuxel-icon-fallback" data-icon-state="fallback"' + originAttr + ' aria-hidden="true">' + esc(glyph) + '</span>') +
        '<img class="nuxel-icon-img" src="' + esc(src) + '" alt="' + name + '" width="48" height="48" ' +
        'loading="' + loading + '" fetchpriority="' + priority + '" draggable="false" decoding="async" ' +
        'data-icon-src="' + esc(src) + '" data-icon-state="pending"' + originAttr + '>';
}


/* Remove any fallback glyph that still sits next to a decoded icon image.
   Safe to call repeatedly (dock/grid re-renders, app drawer open, reload). */
function nuxelSweepIconFallbacks(root) {
    try {
        var scope = root || document;
        scope.querySelectorAll('img.nuxel-icon-img').forEach(function (img) {
            var loaded = img.dataset.iconState === 'loaded' || (img.complete && img.naturalWidth > 0);
            if (!loaded) return;
            if (img.dataset.iconState !== 'loaded') img.dataset.iconState = 'loaded';
            var f = img.previousElementSibling;
            if (f && f.classList && f.classList.contains('nuxel-icon-fallback')) {
                f.hidden = true;
                f.remove();
            }
            var well = img.parentElement;
            if (well) well.dataset.iconLoaded = '1';
        });
        // Belt and braces: an external icon whose well still carries a glyph
        // node (e.g. after an innerHTML swap that reordered nodes) loses it now.
        scope.querySelectorAll('[data-icon-origin="gtk"] .nuxel-icon-fallback, [data-icon-origin="flatpak"] .nuxel-icon-fallback')
            .forEach(function (f) {
                var img = f.nextElementSibling;
                if (img && img.classList && img.classList.contains('nuxel-icon-img') &&
                    (img.dataset.iconState === 'loaded' || (img.complete && img.naturalWidth > 0))) {
                    f.remove();
                }
            });
    } catch (e) { /* cosmetics must never break the launcher */ }
}


/* Attach a real load/error listener to every icon image that does not have one
   yet, then sweep.  Called after dock/grid rebuilds and on DOM insertion. */
function nuxelAttachIconFallbacks(root) {
    try {
        var scope = root || document;
        scope.querySelectorAll('img.nuxel-icon-img').forEach(function (img) {
            if (!img.__nuxelFallbackBound) {
                img.__nuxelFallbackBound = true;
                img.addEventListener('load', function () {
                    img.dataset.iconState = 'loaded';
                    var f = img.previousElementSibling;
                    if (f && f.classList && f.classList.contains('nuxel-icon-fallback')) {
                        f.hidden = true;
                        f.remove();
                    }
                    if (img.parentElement) img.parentElement.dataset.iconLoaded = '1';
                });
                img.addEventListener('error', function () {
                    img.dataset.iconState = 'error';
                    var f = img.previousElementSibling;
                    if (f && f.classList && f.classList.contains('nuxel-icon-fallback')) f.hidden = false;
                });
            }
        });
    } catch (e) { /* cosmetics must never break the launcher */ }
    nuxelSweepIconFallbacks(scope);
}

/* Tag the icon well with the icon's real origin.  Called after any grid/dock
   render; idempotent and cheap (one attribute write per well). */
function nuxelTagIconWells(root) {
    try {
        var scope = root || document;
        scope.querySelectorAll('.app-item[data-app-id]').forEach(function (item) {
            var well = item.querySelector('.app-icon');
            if (!well) return;
            var img = well.querySelector('img.nuxel-icon-img');
            var origin = (img && img.dataset.iconOrigin) || (well.firstElementChild && well.firstElementChild.dataset && well.firstElementChild.dataset.iconOrigin);
            if (!origin) {
                var app = window.appRegistry && window.appRegistry.getApp ? window.appRegistry.getApp(item.dataset.appId) : null;
                if (app) origin = nuxelIconOrigin(app);
            }
            if (origin && well.dataset.iconOrigin !== origin) well.dataset.iconOrigin = origin;
        });
    } catch (e) { /* cosmetics must never break the launcher */ }
}

/* One capture-phase listener owns every icon decode outcome for the whole
   launcher (Home pages, dock, drawer, folders, search).  Ignores in-flight
   nodes; runs once per image. */
var _nuxelIconDelegationInstalled = false;
function nuxelInstallIconDelegation() {
    if (_nuxelIconDelegationInstalled || typeof document === 'undefined') return;
    _nuxelIconDelegationInstalled = true;
    var mark = function (img, state) {
        if (!img || !img.classList || !img.classList.contains('nuxel-icon-img')) return;
        if (img.dataset.iconState === state) return;
        img.dataset.iconState = state;
        var f = img.previousElementSibling;
        if (f && f.classList && f.classList.contains('nuxel-icon-fallback')) {
            if (state === 'loaded') { f.hidden = true; f.remove(); }
            else f.hidden = false;
        }
        if (state === 'loaded' && img.parentElement) img.parentElement.dataset.iconLoaded = '1';
    };
    document.addEventListener('load', function (ev) {
        var t = ev.target;
        if (t && t.tagName === 'IMG') mark(t, 'loaded');
    }, true);
    document.addEventListener('error', function (ev) {
        var t = ev.target;
        if (t && t.tagName === 'IMG') mark(t, 'error');
    }, true);
}
if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', nuxelInstallIconDelegation);
    else nuxelInstallIconDelegation();
}

try {
    window.NuxelAppIcon = nuxelAppIcon;
    window.NuxelSweepIconFallbacks = nuxelSweepIconFallbacks;
    window.NuxelAttachIconFallbacks = nuxelAttachIconFallbacks;
    window.NuxelTagIconWells = nuxelTagIconWells;
    window.NuxelInstallIconDelegation = nuxelInstallIconDelegation;
    window.NuxelIconOrigin = nuxelIconOrigin;
    window.NuxelIconManifest = Object.freeze(Object.assign({}, NUXEL_APP_ICON_ASSETS));
} catch (e) { /* non-DOM registry test */ }

// App state management
class AppRegistry {
    constructor() {
        this.apps = new Map(Object.entries(NUXEL_APPS));
        this.userApps = new Map();
        this.recentApps = [];
        this.maxRecentApps = 10;
        // Apps that exist only because NuxTore registered them.  They must be
        // able to disappear again when the user presses Remove; static built-in
        // apps are never removed by a registry refresh.
        this.canonicalDynamicIds = new Set();
        this.lastRegistryDelta = { added: 0, removed: 0 };
        /* Home's dock is ONLY a pin list.  The four default pins are the
         * launcher's own choice; every docked app remains a completely normal
         * app (same drawer entry, same grid behaviour, same launch path). */
        /* Default 4th pin is the PenGuru Squad app.  Contacts is NOT an
         * automatic pin; it appears in the drawer/Home like any other app and
         * can be pinned from Home Settings -> Dock (or unpinned again). */
        this.dockDefaults = ['nuxel-dialer', 'nuxel-messages', 'org.nuxel.Terminal', 'org.nuxel.PenGuru'];
        this._loadState();
        // Keep legacy Calls out of old user snapshots without disturbing Phone.
        const stale = 'org.gnome.Calls';
        this.userApps.delete(stale);
        this.recentApps = this.recentApps.filter(id => id !== stale);
        if (this.dockIds) this.dockIds = this.dockIds.filter(id => id !== stale);
    }

    /* ---- dock pins (Home setting; not an app property) --------------------
     * dockIds is the ordered list of pinned apps, or null for "defaults".
     * The list is independent of the app registry, so any app can be pinned,
     * unpinned, reordered, or the whole dock turned off. */
    dockEnabled() { return this.dockEnabledFlag !== false; }
    setDockEnabled(on) {
        this.dockEnabledFlag = on !== false;
        this._saveState();
        try { document.dispatchEvent(new CustomEvent('nuxel:app-registry-changed', { detail: { dock: true } })); } catch (e) {}
    }
    dockPins() {
        const ids = Array.isArray(this.dockIds) ? this.dockIds : this.dockDefaults;
        const out = [];
        for (const id of ids) {
            const app = this.getApp(id);
            if (app) out.push(id);
        }
        return out;
    }
    setDockPins(ids) {
        const seen = new Set();
        this.dockIds = (Array.isArray(ids) ? ids : [])
            .filter(id => typeof id === 'string' && id && !seen.has(id) && (seen.add(id), true))
            .slice(0, 5);
        this._saveState();
        try { document.dispatchEvent(new CustomEvent('nuxel:app-registry-changed', { detail: { dock: true } })); } catch (e) {}
    }
    pinToDock(id) {
        if (!this.getApp(id)) return false;
        const pins = this.dockPins().filter(x => x !== id);
        if (pins.length >= 5) pins.shift();
        pins.push(id);
        this.dockIds = pins;
        this._saveState();
        try { document.dispatchEvent(new CustomEvent('nuxel:app-registry-changed', { detail: { dock: true } })); } catch (e) {}
        return true;
    }
    unpinFromDock(id) {
        this.dockIds = (Array.isArray(this.dockIds) ? this.dockIds : this.dockDefaults).filter(x => x !== id);
        this._saveState();
        try { document.dispatchEvent(new CustomEvent('nuxel:app-registry-changed', { detail: { dock: true } })); } catch (e) {}
        return true;
    }
    isDocked(id) { return this.dockPins().includes(id); }

    /* PWNAGE-45000: merge the canonical Bridge/registry file into Home.
       Static entries remain the offline baseline; the registry is authoritative
       for status/paths and adds local catalog apps NuxTore has registered.
       Case-only aliases are collapsed onto one canonical id. */
    applyCanonicalRegistry(doc) {
        const aliases = { 'org.nuxel.NuxTore': 'org.nuxel.Nuxtore',
                          'org.nuxel.Snekbyte': 'org.nuxel.SnekByte' };
        const canonical = (id) => aliases[id] || id;
        // A transport/provider error is not an authoritative uninstall snapshot.
        if (!doc || doc.available === false || !Array.isArray(doc.apps) ||
            doc.apps.some(raw => !raw || typeof raw.id !== 'string' || !raw.id.trim())) {
            this.lastRegistryDelta = { added: 0, removed: 0, updated: 0, changed: false };
            return 0;
        }
        const incoming = doc.apps.filter(app => app.id !== 'org.gnome.Calls');
        const flatpakIncomplete = doc.flatpak && doc.flatpak.available === false;
        let changed = false;
        let added = 0, removed = 0, updated = 0;
        const incomingIds = new Set();
        for (const raw of incoming) {
            if (!raw || !raw.id) continue;
            const id = canonical(raw.id);
            incomingIds.add(id);
            const known = this.apps.has(id);
            if (!known) { added++; changed = true; }
            const prev = this.apps.get(id) || {};
            const merged = Object.assign({}, prev, raw, { id });
            if (!merged.name) merged.name = id;
            /* The registry doc uses icon_asset; the launcher renderer reads
             * iconAsset.  Carry both so a launcher-added icon survives the
             * registry refresh (e.g. the PenGuru Squad artwork). */
            if (!raw.iconAsset && raw.icon_asset) merged.iconAsset = raw.icon_asset;
            else if (!merged.iconAsset && merged.icon_asset) merged.iconAsset = merged.icon_asset;
            if (!merged.type) merged.type = 'pwa';
            if (!merged.url && merged.native_binary) merged.url = id + '://';
            // Preserve object identity on a no-op poll. Alias canonicalization
            // alone is not a registry change on every response.
            if (!known || JSON.stringify(prev) !== JSON.stringify(merged)) {
                if (known) updated++;
                changed = true;
                this.apps.set(id, merged);
            }
        }
        // NuxTore removal unregisters the app in the canonical registry.  Drop
        // catalogue-installed entries that are no longer present, while never
        // touching the offline static baseline.
        for (const id of Array.from(this.canonicalDynamicIds)) {
            const previous = this.apps.get(id);
            if (flatpakIncomplete && previous && (previous.flatpak_id ||
                String(previous.install_source || '').startsWith('flatpak:'))) {
                incomingIds.add(id);
                continue;
            }
            if (!incomingIds.has(id) && !Object.prototype.hasOwnProperty.call(NUXEL_APPS, id)) {
                if (this.apps.delete(id)) { changed = true; removed++; }
            }
        }
        this.canonicalDynamicIds = new Set(Array.from(incomingIds)
            .filter(id => !Object.prototype.hasOwnProperty.call(NUXEL_APPS, id)));
        // Drop legacy case variants if both somehow exist.
        for (const legacy of Object.keys(aliases)) {
            if (legacy !== aliases[legacy] && this.apps.has(legacy)) {
                this.apps.delete(legacy); changed = true;
            }
        }
        this.lastRegistryDelta = { added, removed, updated, changed };
        if (changed) {
            try { document.dispatchEvent(new CustomEvent('nuxel:app-registry-changed', { detail: { count: incoming.length, added, removed, updated, source: 'flatpak+registry' } })); } catch (e) {}
        }
        return incoming.length;
    }

    refreshFromBridge() {
        // Focus, visibility, app-close and the polling timer can fire together.
        // One in-flight refresh owns the bridge request and resulting render.
        if (this._bridgeRefresh) return this._bridgeRefresh;
        const pending = this._refreshFromBridge();
        this._bridgeRefresh = pending;
        const clear = () => { if (this._bridgeRefresh === pending) this._bridgeRefresh = null; };
        pending.then(clear, clear);
        return pending;
    }

    async _refreshFromBridge() {
        // The launcher is served from :8000 while the bridge API is :8080.
        // Use the shared authenticated client when the module has loaded, then
        // fall back to the loopback API (dev mode allows loopback without a
        // token).  The old relative fetch returned 404 on the handset because
        // nuxel-web does not proxy /api/v1.
        let doc = null;
        try {
            if (window.NuxelBridge && typeof window.NuxelBridge.call === 'function') {
                doc = await window.NuxelBridge.call('apps', 'registry', {});
            }
        } catch (e) { doc = null; }
        if (!doc || !Array.isArray(doc.apps)) {
            try {
                const res = (window.NuxelBridge && typeof window.NuxelBridge.bridgeFetch === 'function')
                    ? await window.NuxelBridge.bridgeFetch('/apps/registry', { cache: 'no-store' })
                    : await fetch('http://127.0.0.1:8080/api/v1/apps/registry', { cache: 'no-store' });
                if (!res.ok) return 0;
                doc = await res.json();
            } catch (e) { return 0; }
        }
        const n = this.applyCanonicalRegistry(doc);
        const delta = this.lastRegistryDelta || { added: 0, removed: 0 };
        if (delta.changed) {
            try {
                if (window.launcher && window.launcher._renderAppGrid) window.launcher._renderAppGrid();
            } catch (e) {}
        }
        return n;
    }

    /* Software installs happen in a separate foreground app.  Poll while Home
       is alive and refresh immediately whenever Home becomes visible again, so
       a newly installed Flatpak reaches the drawer (and Home when unlocked)
       without a reboot. */
    startBridgeWatch(intervalMs) {
        if (this._bridgeWatchTimer) return;
        const interval = Math.max(10000, Number(intervalMs) || 30000);
        this._bridgeWatchTimer = setInterval(() => {
            if (typeof document !== 'undefined' && document.hidden) return;
            this.refreshFromBridge();
        }, interval);
        if (typeof document !== 'undefined' && document.addEventListener) {
            document.addEventListener('visibilitychange', () => {
                if (!document.hidden) this.refreshFromBridge();
            });
            document.addEventListener('app:lifecycle', (ev) => {
                if (ev && ev.detail && ev.detail.state === 'CLOSED') this.refreshFromBridge();
            });
        }
        if (typeof window !== 'undefined' && window.addEventListener) {
            window.addEventListener('focus', () => this.refreshFromBridge());
            window.addEventListener('nuxel:app-closed', () => this.refreshFromBridge());
        }
    }

    getAllApps() {
        /* App records keep their static `docked` metadata only as the
         * registry's default hint; the dock itself is the Home pin list. */
        const apps = [...this.apps.values()];
        // Merge user-installed apps
        for (const app of this.userApps.values()) {
            apps.push(app);
        }
        return apps.sort((a, b) => a.name.localeCompare(b.name));
    }

    getDockedApps() {
        if (!this.dockEnabled()) return [];
        return this.dockPins().map(id => this.getApp(id)).filter(Boolean);
    }

    getAppsByCategory(category) {
        return this.getAllApps().filter(app => app.category === category);
    }

    getApp(id) {
        return this.apps.get(id) || this.userApps.get(id);
    }

    addRecentApp(appId) {
        // Remove if already present
        this.recentApps = this.recentApps.filter(id => id !== appId);
        // Add to front
        this.recentApps.unshift(appId);
        // Limit size
        if (this.recentApps.length > this.maxRecentApps) {
            this.recentApps = this.recentApps.slice(0, this.maxRecentApps);
        }
        this._saveState();
    }

    getRecentApps() {
        return this.recentApps
            .map(id => this.getApp(id))
            .filter(app => app !== undefined);
    }

    searchApps(query) {
        const q = query.toLowerCase().trim();
        if (!q) return [];

        const results = [];
        // Results are sorted below by relevance then name; sorting the entire
        // registry first is redundant (equal-name ties keep insertion order).
        for (const app of [...this.apps.values(), ...this.userApps.values()]) {
            const nameMatches = app.name.toLowerCase().includes(q);
            if (nameMatches || app.description.toLowerCase().includes(q) ||
                app.category.toLowerCase().includes(q)) {
                results.push({
                    ...app,
                    matchType: nameMatches ? 'name' : 'description',
                });
            }
        }

        // Sort by relevance
        results.sort((a, b) => {
            const aScore = a.matchType === 'name' ? 0 : 1;
            const bScore = b.matchType === 'name' ? 0 : 1;
            if (aScore !== bScore) return aScore - bScore;
            return a.name.localeCompare(b.name);
        });

        return results;
    }

    launchApp(appId) {
        const app = this.getApp(appId);
        if (!app) {
            console.error(`App not found: ${appId}`);
            return false;
        }

        this.addRecentApp(appId);

        // Dispatch launch event (and return the contract Status so native
        // launch callers can distinguish acceptance from a dead registry id).
        const event = new CustomEvent('app:launch', {
            detail: { app },
            bubbles: true,
        });
        document.dispatchEvent(event);

        // Handle based on type
        if (app.type === 'pwa') {
            // Open PWA via iframe or navigation
            this._launchPwa(app);
        } else if (app.type === 'native') {
            // Launch native app via custom protocol or xdg-open
            this._launchNative(app);
        }
        return true;
    }

    _launchPwa(app) {
        console.log(`Launching PWA: ${app.name} (${app.url})`);
        // In a real implementation, this would:
        // 1. Check if PWA is already open (via service worker)
        // 2. Focus existing window or open new one
        // 3. Request capabilities from nuxel-bridge
        
        // Open in fullscreen iframe or new window
        const event = new CustomEvent('pwa:open', {
            detail: {
                app: app,
                url: app.url,
            },
            bubbles: true,
        });
        document.dispatchEvent(event);
    }

    _launchNative(app) {
        console.log(`Launching native app: ${app.name} (${app.url})`);
        
        // Try xdg-open for custom protocol URLs
        try {
            // Use nuxel-bridge to request launch
            const event = new CustomEvent('native:launch', {
                detail: {
                    app: app,
                    url: app.url,
                },
                bubbles: true,
            });
            document.dispatchEvent(event);
        } catch (e) {
            console.error(`Failed to launch native app: ${e}`);
        }
    }

    installApp(manifest) {
        const app = {
            id: manifest.id || `user-${Date.now()}`,
            name: manifest.name || 'Unknown App',
            icon: manifest.icon || '📱',
            color: manifest.color || '#555',
            category: manifest.category || 'tools',
            type: 'pwa',
            url: manifest.start_url || '/',
            description: manifest.description || '',
            capabilities: manifest.capabilities || [],
            docked: false,
            userInstalled: true,
        };

        this.userApps.set(app.id, app);
        this._saveState();

        const event = new CustomEvent('app:installed', {
            detail: { app },
            bubbles: true,
        });
        document.dispatchEvent(event);

        return app;
    }

    uninstallApp(appId) {
        if (this.userApps.has(appId)) {
            this.userApps.delete(appId);
            this._saveState();

            const event = new CustomEvent('app:uninstalled', {
                detail: { appId },
                bubbles: true,
            });
            document.dispatchEvent(event);
            return true;
        }
        return false;
    }

    _saveState() {
        try {
            const state = {
                recentApps: this.recentApps,
                userApps: [...this.userApps.entries()],
                dockIds: Array.isArray(this.dockIds) ? this.dockIds : null,
                dockEnabled: this.dockEnabledFlag !== false,
            };
            localStorage.setItem('nuxel-app-registry', JSON.stringify(state));
        } catch (e) {
            console.warn('Failed to save app state:', e);
        }
    }

    _loadState() {
        try {
            const raw = localStorage.getItem('nuxel-app-registry');
            if (raw) {
                const state = JSON.parse(raw);
                // A59 shipped a case-skewed id. Preserve the owner's recents
                // while migrating to the canonical app/manifest id.
                this.recentApps = (state.recentApps || [])
                    .map(id => id === 'org.nuxel.Snekbyte' ? 'org.nuxel.SnekByte' : id)
                    .filter((id, index, ids) => ids.indexOf(id) === index);
                if (Array.isArray(state.dockIds)) this.dockIds = state.dockIds.slice();
                if (state.dockEnabled === false) this.dockEnabledFlag = false;
                if (state.userApps) {
                    this.userApps = new Map(state.userApps);
                    if (this.userApps.has('org.nuxel.Snekbyte')) {
                        this.userApps.delete('org.nuxel.Snekbyte');
                    }
                }
            }
        } catch (e) {
            console.warn('Failed to load app state:', e);
        }
    }
}

// Create global instance
const appRegistry = new AppRegistry();
// A33: registry revision + launcher deeplinks.  manifest.json's shortcuts
// (Terminal / Settings / Live Console) resolve to ./index.html#app=<id>, so the
// launcher has to honour that hash - otherwise the shortcuts would be a manifest
// promise the OS never keeps.
try { window.NUXEL_REGISTRY_VERSION = NUXEL_REGISTRY_VERSION; } catch (e) { /* ignore */ }

function nuxelLaunchFromHash(hash) {
    const m = /(?:^#|&)app=([^&]+)/.exec(hash || '');
    if (!m) return false;
    const id = decodeURIComponent(m[1]);
    if (!appRegistry.getApp(id)) {
        console.warn('[registry] deeplink unknown app: ' + id);
        return false;
    }
    // Wait for the launcher to be wired (app.js publishes window.nuxel on
    // DOMContentLoaded) before dispatching the launch event.
    const go = () => appRegistry.launchApp(id);
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => setTimeout(go, 0));
    else setTimeout(go, 0);
    return true;
}
try {
    window.addEventListener('hashchange', () => nuxelLaunchFromHash(window.location.hash));
    if (window.location.hash) nuxelLaunchFromHash(window.location.hash);
} catch (e) { /* no DOM (offline registry test) */ }
// A32: expose the registry to the launcher host (hardware-button remapping needs
// the authoritative app list) and to same-origin PWA iframes (Settings).
try { window.appRegistry = appRegistry; } catch (e) { /* ignore */ }
