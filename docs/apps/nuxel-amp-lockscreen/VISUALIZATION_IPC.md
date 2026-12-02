# Visualization IPC

Because MPRIS2 has no spectrum interface, Nuxel Amp adds a narrowly scoped
companion interface on the same session-bus object `/org/mpris/MediaPlayer2`:

```
org.nuxel.Amp.Visualizer
  method SetVisible(b in)
  method GetLevels() -> ad      # 24 normalised band levels (0..1)
  signal Spectrum(ad)
  property Visible (b, read)
```

`SetVisible(true)` keeps the GStreamer `spectrum` element producing post-messages
while playing, even when the GTK window is backgrounded or the device is locked.
The app's own GTK redraw stays gated by window visibility, so spectrum is not
wasted at the screen-off stage when no visualizer consumer exists.
