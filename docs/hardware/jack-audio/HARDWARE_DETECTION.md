# Nuxel 3.5 mm Headphone Jack — Hardware Detection

## Provider
- `madera-extcon` extcon node (`/sys/class/extcon/extcon1`)
- Kernel input device `Name="Headset" Phys=madera/extcon` (event8)

## State format
```
MECHANICAL=1   # connector physically present
MICROPHONE=0   # TRRS mic ring grounded => no headset mic
HEADPHONE=1    # left/right audio present
```

## Classification (capability-aware)
| MECHANICAL | MICROPHONE | HEADPHONE | accessory_type |
|---|---|---|---|
| 1 | 0 | 1 | headphones_without_microphone |
| 1 | 1 | 1 | headset_with_microphone |
| 0 | 0 | 0 | none |
| other | * | * | unknown |

`available` (headphone output present) = `HEADPHONE==1 && MECHANICAL==1`.

## Event-driven path
`nuxel-soundd` reads the extcon state on each reconcile (2 s) AND wakes on
`SUBSYSTEM=extcon` / `madera` uevents. No polling loop is added; the existing
reconcile interval plus uevent wake drives jack transition detection.
