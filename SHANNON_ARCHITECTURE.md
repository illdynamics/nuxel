# Nuxel Shannon | Native telecommunications architecture

**Review draft — 2026-11-30.** Logical view derived from owner-supplied checkpoints and historical component names, not a current source or runtime audit. Boxes describe responsibilities, not necessarily separate processes. Bidirectional arrows describe intended paths, not confirmed reception. The agent must resolve actual process names, file paths, APIs, routes and service ownership before publishing. Reference hardware: Galaxy S10+ / beyond2lte, Exynos 9820, S5000AP/Shannon, downstream Linux 4.14.

```mermaid
flowchart TB
  subgraph AP[Application processor — native Linux userspace]
    direction TB
    UI[Phone / Messaging / network UI]
    CTRL[Radio control / D-Bus API]
    RFS[RFS service / constrained file policy]
    IPC[CP lifecycle / SIPC5 transport and framing]
    IMS[IMS registration / SIP / SMS over IMS]
    RTP[RTP media / codec / jitter and RX-TX]
    NET[Bearer and IP routing / LTE data + IMS]
    AUDIO[Pulse-compatible audio / capture / playback / routing]
    UI <-->|control and state| CTRL
    UI <--> IMS
    CTRL <--> IPC
    CTRL <--> RFS
    CTRL <--> IMS
    RFS <--> IPC
    CTRL <--> NET
    IMS <-->|SDP / media configuration| RTP
    RTP <--> AUDIO
    IMS <-->|SIP and SMS| NET
    RTP <-->|RTP media — RX unverified| NET
  end
  subgraph K[Linux kernel — Android-derived downstream 4.14]
    direction LR
    MIF[Samsung modem interface / SIPC5 SHMEM UAPI]
    IP[Cellular netdev / rmnet family]
    ALSA[ALSA / ASoC / codec and route drivers]
  end
  IPC <--> MIF
  NET <--> IP
  AUDIO <--> ALSA
  subgraph HW[Physical hardware and firmware]
    direction LR
    CP[Shannon S5000AP CP / proprietary firmware]
    IO[Microphone / earpiece / speaker]
  end
  MIF <-->|control and RFS via SHMEM| CP
  IP <-->|logical cellular data path| CP
  ALSA <--> IO
  CP <-->|LTE radio| CARRIER[Carrier network / IMS core / remote endpoint]
  classDef users fill:#e0f2fe,stroke:#0369a1,color:#0c2340
  classDef media fill:#fff1d6,stroke:#b45309,color:#422006
  classDef kernel fill:#e2e8f0,stroke:#475569,color:#0f172a
  classDef hardware fill:#e7e5e4,stroke:#78716c,color:#292524
  class UI,CTRL,RFS,IPC,IMS,NET users
  class RTP,AUDIO media
  class MIF,IP,ALSA kernel
  class CP,IO,CARRIER hardware
```

## Read the diagram correctly

- Control: native radio service and transport coordinate CP state, SIPC5 framing and RFS. Historical search hints: `nuxel-radiod`, `nl.nuxel.Radio1`, `sipc5_fmt`, `rfs_policy`, `/dev/umts_*`. These must be verified against the installed build.
- IP and signaling: LTE data and IMS may use distinct bearer contexts. SIP registration, call signaling and SMS-over-IMS are logically separate from RTP media; actual interface names, socket binding and transport details must be traced. The carrier network includes its IMS infrastructure and remote peer. No fixed carrier addresses are shown.
- Media: negotiated SDP configures media endpoints/codec; capture and playback go through native audio APIs and kernel sound drivers. The arrows represent intended logical paths. No claim that every shown component exists as a standalone daemon, or that RTP necessarily traverses exactly the depicted interface in the current build.
- Boundary: Android-derived Linux kernel code and proprietary CP firmware are not Android userspace. The intended no-Android-userspace telecom path must be proven by dependency audit and runtime evidence. This is not a claim of fully open-source firmware, mainline kernel or universal device support.

## Latest supplied acceptance checkpoint

| Gate | Status at supplied checkpoint |
|---|---|
| LTE internet | Owner-reported working |
| IMS and SMS over IMS | Owner-reported working; direction-specific evidence to verify |
| Outgoing VoLTE establishment | Owner-supplied ACTIVE, SIP 100 and 200 |
| Audio capture | Pulse open 48000 Hz; capture frames 200, xruns 0 |
| RTP transmission | TX 200 |
| RTP reception | RX 0 — unresolved |
| Audio playback | Frames 0, written 0 — unresolved |
| Audible beeps | Owner heard tones; origin unknown |
| Full-duplex speech, earpiece, speaker, restoration | Not yet verified by supplied evidence |
| No Android userspace dependency | Design goal; runtime audit required |

See the release prompt for evidence criteria. Update this table only from the current authorized physical and runtime evidence. Do not publish the design as a verified runtime trace without reconciliation.
