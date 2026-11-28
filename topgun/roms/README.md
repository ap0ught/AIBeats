# ROMs are not included

Bring your own dump. The player expects patched files in this directory; see
`../README.md` for the application order (clean ROM → author's MMC5 IPS →
`../top-gun-mmc5-guidance-v2.ips`).

| file | headerless CRC32 | headerless SHA-1 | notes |
| --- | --- | --- | --- |
| `Top Gun (USA).nes` | `4E22368D` | `C192B29063912E15A8E91A97F4785EAEB4A13FB9` | the original Rev 0 used by the reference movie; MD5(PRG+CHR) `019214d25e5b2b340e2270bdeab5b520` |
| `Top Gun (USA) (Rev 1).nes` | `CF6D0D7A` | `C0FCC0E837E3EC8B075685BB27908037CB57AF2A` | accepted by the author's MMC5 IPS, but the reference TAS is for Rev 0 |

Both clean dumps are 131,088-byte headered iNES files (8 × 16 KiB PRG, CHR
RAM, mapper 2). After both IPS patches the expected v2 file is 262,160 bytes
with SHA-256 `92dddaa6dfaabc1c0179d43a4a0a8eac73da317037b82eb3b10c9a6cb17d83b8`.

Set `TOPGUN_ROM` to point the player at a patched ROM stored elsewhere.
