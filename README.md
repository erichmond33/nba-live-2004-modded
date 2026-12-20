# NBA Live 04 Arcade

A Python patcher for the US PlayStation 2 release of NBA Live 2004 (`SLUS_207.55`). Build a single arcade ISO for PCSX2 with exaggerated player sizes, high-powered shooting sliders, and bouncy rims and backboards.

## Game images

- [Prebuilt Arcade v8 ISO on Google Drive](https://drive.google.com/file/d/1-PR1h8Kw61KqFM7VpTY8ah4tA9PVB2JH/view?usp=drive_link) — Open the downloaded ISO directly in PCSX2. Skip the build steps.
- [Original NBA Live 2004 on Vimm’s Lair](https://vimm.net/vault/8893) — US PlayStation 2 listing for the base game. Use the unmodified ISO for the build below.

## Build and play

Use Python 3.9 or newer and your own original, unmodified USA ISO. The patcher uses the standard library. Allow about 3.3 GiB of free space for each output and another 3.3 GiB for a temporary rebuild.

From the repository root, put your original disc image at `input.iso` or point the environment variable at it.

```sh
export NBA_LIVE_ISO="/path/to/NBA Live 2004 (USA).iso"
python3 combined.py
python3 combined.py --verify
```

Open **Live 04 - Arcade v8.iso** directly in PCSX2. Start a fresh exhibition with default rosters. Saved rosters and save states can override changes. If the menu shows old slider settings, select a built-in gameplay preset again after recording any settings you want to keep.

The builder reads the original, checks the expected disc layout, and verifies the output before replacing an existing build. Keep `arcade-v8-settings.json` next to the output. If verification fails, move the existing output and settings aside together and rebuild from the original.

## Matchups

| Team | Height | Weight | Ratings |
| --- | --- | --- | --- |
| Dallas Mavericks | Mixed | Mixed | 99 |
| Toronto Raptors | Mixed | Mixed | 100 |
| San Antonio Spurs | Original | Original | 99 |
| Los Angeles Lakers | 10 ft | 600 lb | Original |
| Philadelphia 76ers | 20 in | 10 lb | Original |
| Houston Rockets | 10 ft | 10 lb | Original |
| Denver Nuggets | 20 in | 600 lb | Original |
| Chicago Bulls | Original | 600 lb | Original |
| Boston Celtics | Original | 10 lb | Original |

Dallas and Toronto cycle through five builds ranging from 20 inches to 10 feet and 10 to 600 pounds. Other regular teams retain their stock rosters. Try Chicago vs Boston to isolate weight, or Dallas vs Toronto for mixed lineups.

## Gameplay

Both built-in presets start global speed and nine user offensive sliders at 100. At that setting, v8 scales speed to the equivalent of 130 on the original scale, ball handling to 150, and shooting, dunking and layup parameters to 200. These figures describe the conversion formulas. The game can still cap outcomes. CPU-specific sliders are unchanged.

The default build increases rim, backboard and floor bounce, preserves more horizontal speed on floor contact, and requests a larger ball. It also changes dunk selection, lob distance checks and the scoring radius. Full-court dunks and guaranteed shots are unconfirmed.

## Customize

Close PCSX2 before rebuilding. Each invocation starts from the defaults and updates the same output. Combine options in one command to keep multiple changes.

```sh
python3 combined.py --help
python3 combined.py --classic-rebounds --bounce 0
python3 combined.py --no-reach --rim-radius 0
python3 combined.py
```

- `--classic-rebounds --bounce 0` restores original floor, backboard and rim bounce.
- `--no-reach --rim-radius 0` restores stock range and scoring checks.
- `--court` and `--hoop` change selected coordinate and collision limits. Visible geometry stays in place.
- `--magnet` can trap rebounds at the rim. Leave it off for normal play.
- `--falls` and `--turbo` exchange animation choices. These options are experimental.

For a separate size-only diagnostic build, run `python3 recovery.py`. It uses the earlier roster preset and leaves the game executable and startup settings untouched.

## Tests

```sh
python3 -m unittest discover -v
```

Disc-dependent tests skip when the original ISO is unavailable. The tests check packed fields, patch locations, slider conversions and simulated rim logic. Test gameplay separately in PCSX2.

Keep game images, extracted assets, memory cards and emulator files out of Git. The repository contains the patcher and tests only.
