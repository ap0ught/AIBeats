# The cartridge goes here

Put your own dump of the game in this directory as:

```
Legend of Zelda, The (USA) (Rev 1).nes
```

The file is **never committed** — `.gitignore` excludes `*.nes`.

This is the same cartridge as the First Quest run in `zelda/`: the Second Quest is selected from the saved game,
so the run starts from power-on with a new Second Quest file registered. Make sure no battery save of your own
is loaded; `verify_bk2.py` uses an empty save folder.

## Hashes

| | SHA-1 |
|---|---|
| whole `.nes` file (with its 16-byte iNES header) | `3701381A82FC7D52B2DD3E8892047B30A114AB43` |
| headerless (PRG + CHR, the game data No-Intro lists) | `BE2F5DC8C5BA8EC1A344A71F9FB204750AF24FE7` |

To check what you have:

```
sha1sum "Legend of Zelda, The (USA) (Rev 1).nes"
tail -c +17 "Legend of Zelda, The (USA) (Rev 1).nes" | sha1sum      # headerless: the hash that identifies the game
```

The headerless hash is the one that identifies the build; BizHawk's movie header also uses it. A dump with a
different 16-byte iNES header has a different whole-file hash and is still the same game.

`verify_bk2.py` requires the headerless SHA-1 above and fails with a clear error if the ROM is not that build.
