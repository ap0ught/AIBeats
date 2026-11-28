# Emulator save states

No save states are committed: they contain game data. To recreate the
carrier-approach state used by the landing search, run
`python landing/make_state.py` from this directory with your own patched ROM
and the reference movie (see `landing/README.md`). The reference state was
taken at frame 12,873 and had SHA-256
`62abdbf94a267c69e16a471a3d5baca6f951b170a5161d0f417cfaefb22c19f4`; use that
to confirm you recreated the same point.
