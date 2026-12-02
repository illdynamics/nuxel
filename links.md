# Nuxel Shannon — IRC link sheet

Prepared 2026-11-30 for the Sailfish OS community meeting (10 December 2026, 17:00 UTC / 18:00 CET). This is a preparation sheet, not a claim of accepted agenda or published driver pack.

## Existing public links

- Nuxel OS source: https://github.com/illdynamics/nuxel (public repository confirmed)
- Nuxel project website: https://nuxel.dev (listed by the repository; direct access could not be verified in this session)
- Nuxel documentation directory: https://github.com/illdynamics/nuxel/tree/main/docs (directory listed on public repo; exact current docs need review)
- Sailfish meeting proposal: https://forum.sailfishos.org/t/community-meeting-on-december-10-2026/37080
- Live IRC: https://webchat.oftc.net/?channels=%23sailfishos-meeting
- Matrix bridge: https://matrix.to/#/#_oftc_#sailfishos-meeting:matrix.org
- Public meeting logs: https://irclogs.sailfishos.org/meetings/sailfishos-meeting/2026/

## Release links — replace placeholders only after review and publication

- Proposed standalone repo (NOT verified or published): `https://github.com/illdynamics/nuxel-shannon`
- Reviewed release/tag: `<PUBLIC_RELEASE_URL>`
- Architecture diagram: `<PINNED_ARCHITECTURE_MD_OR_PDF_URL>`
- Build and porting guide: `<PINNED_BUILD_AND_PORTING_URL>`
- No Android userspace evidence: `<PINNED_RUNTIME_AUDIT_URL>`
- Hardware validation and known limitations: `<PINNED_VALIDATION_URL>`
- License / provenance / SBOM: `<PINNED_LICENSE_PROVENANCE_URL>`
- Public demo video: `<DEMO_VIDEO_URL>`
- Optional extended technical video: `<TECHNICAL_VIDEO_URL>`

The agent must use real commit-permalinks or tagged release assets, verify anonymous read access, remove unpublished placeholders from the IRC message, and not paste private logs or links requiring privileged access. Do not claim final voice acceptance until evidenced.

## IRC paste — safe before final publication (edit by hand with current results)

```text
Nuxel is an immutable Fedora-based native Linux phone OS. Current reference hardware: Galaxy S10+ (Exynos 9820 / beyond2lte, Samsung Shannon modem). Source: https://github.com/illdynamics/nuxel
We are preparing a standalone reusable Shannon/SIPC5/RFS and IMS telecom implementation. LTE data and SMS over IMS are reported working; VoLTE call establishment observed; full-duplex audio validation is still pending in the supplied checkpoint.
We would welcome feedback on adapting reusable transport/modem components to Sailfish oFono and sharing native Linux hardware enablement. The current kernel is downstream Android-derived Linux, with proprietary modem firmware; the target is no Android userspace dependency in the telecom path.
```

## IRC paste — once reviewed assets exist

```text
Source: <PUBLIC_RELEASE_URL>
Architecture: <PINNED_ARCHITECTURE_MD_OR_PDF_URL>
Validation and limitations: <PINNED_VALIDATION_URL>
Native userspace audit: <PINNED_RUNTIME_AUDIT_URL>
Build/porting: <PINNED_BUILD_AND_PORTING_URL>
Demo: <DEMO_VIDEO_URL>
```

Paste only actual verified links and preferably 2–3 at a time. Update claims based on actual acceptance, not aspirations. Do not advertise existing integrations or partnerships.

## Upstream technical references and outreach

- Sailfish cellular telephony architecture: https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Networking/Cellular_Telephony_Architecture/
- Sailfish modem abstraction / oFono: https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Networking/Cellular_Modem_Abstraction/
- Sailfish hardware adaptation: https://docs.sailfishos.org/Develop/HW_Adaptation/
- Sailfish oFono source: https://github.com/sailfishos/ofono
- ModemManager contribution and developer communication: https://modemmanager.org/docs/contribution-guidelines/project-communication/
- ModemManager source: https://gitlab.freedesktop.org/mobile-broadband/ModemManager
- Nura (formerly postmarketOS): https://nura.eco/ and https://nura.eco/source-code/
- Fedora Mobility SIG: https://fedoraproject.org/wiki/Mobility

These are upstream reference points, not confirmed integrations. No Reddit, no invitation-only sites. Meeting participation is subject to agenda approval; propose before 7 December and attend live if accepted.
