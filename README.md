# First-generation N-Gage game catalog

Open `index.html` in a browser. Select EN or RU, find a title, then open its controller table or card inventory. The same directory can be served as a static site. Gameplay links open the credited source. On HTTPS a video can also play through YouTube's standard embedded player after the reader clicks. Embedded playback depends on the uploader's settings.

To edit and rebuild this edition, change `catalog.json` or `site-template.html` and run `python render_site.py` from this checkout. The page generator runs offline on Python 3.8 or newer using only the standard library. Game files and the original collector's working directory are unnecessary. The optional `--approved-media manifest.json` argument adds reviewed images and uses Pillow for image validation.

The companion [ngage-handheld](../../../ngage-handheld) project integrates this library on RG35XXSP. The player includes [NGVM](../../../ngvm-libretro) with [Unicorn](../../../unicorn) and [EKA2L1](../../../eka2l1-libretro). Game imagery belongs to its respective owners.

## Download game folders

The [game catalog](https://abzac.github.io/ngage-catalog/) includes screenshots, controller profiles and empty game folders. Supply the game files from your own collection.

The player release already includes the 28 prepared title folders. The guide also offers one ZIP per prepared game and a combined **Download all prepared game folders** link. Extract at the root of TF-1. Copy your original card files into `Roms/N-Gage/<title>/E/`; the APP belongs under `E/System/Apps/`. Each template includes an empty System directory, the cover and the existing RG35XXSP controls. Empty titles stay hidden on the handheld. The catalog also documents games without a prepared folder.

For a local copy with working downloads run `python build_templates.py` and `python render_site.py` in this directory (Windows or Linux). In GitHub select **Settings → Pages → Source → GitHub Actions**. The Pages workflow builds the downloads and publishes the bilingual guide. Folder names are listed in `template-titles.json`. The editable TF-1 tree is in [Roms/N-Gage](Roms/N-Gage). Copy Roms to a card directly, or use the ZIP downloads built by Actions. Git keeps empty System directories using a harmless .gitkeep marker that the ZIP builder omits. The player builds from an exact catalog commit. Covers and gameplay images retain their original ownership. Credits are shown in the gallery when recorded.

## Firmware and game files

**Phone firmware.** The RG35XXSP player uses the same first-generation Nokia N-Gage (NEM-4) firmware for both emulators. The installer expects a file of **18,612,224 bytes**, MD5 `64a95a4a884cf4cc15a566b856603193`. Copy it to `N-Gage/sym.rom` on TF-1. You can reuse the file from an earlier installation or dump your own phone. The reference copy used for testing is the RetroBIOS file identified by NGVM. [SYM.ROM in RetroBIOS](https://github.com/Abdess/retrobios/blob/main/bios/Nokia/N-Gage/SYM.ROM) · [NGVM release notes](https://github.com/plasticbugs/n-gage/releases/tag/v1.4.1) · [How to dump your phone with EKA2L1's guide](https://eka2l1.github.io/quickstart/ngage/#obtaining-the-n-gage-system-rom)

**Game files.** Copy the contents of an original game card or your backup into `Roms/N-Gage/<title>/E/`, keeping its `System` directory and libraries together. The 2020 Internet Archive collection is a reference for some first-generation game editions. Compatibility depends on the edition and its accompanying files. The handheld test table lists the titles and scenes we actually played. [2020 collection on Internet Archive](https://archive.org/details/ngagecrackedgamescollection) · [RG35XXSP gameplay tests](https://github.com/Abzac/ngage-handheld/blob/main/distribution/COMPATIBILITY.md#games-tested-on-the-rg35xxsp)

## Display frames for the RG35XXSP

The optional pack includes Classic, QD Silver and QD Copper. Each frame has the N-Gage lettering below the game screen. After initial setup, extract the ZIP on your computer and copy its `N-Gage` folder to the root of TF-1. Open `BEZELS.md` in the ZIP for the steps to select a frame in RetroArch. [Download the three display frames (ZIP)](https://raw.githubusercontent.com/Abzac/ngage-catalog/main/bezels/N-Gage-optional-branded-frames.zip)

## What the entries mean

- Each catalog ID identifies a title or a separately documented modification. The collection includes prototypes and related early Symbian titles. The number of entries is a count of this collection.
- `referenceInstalled` records presence in the last captured RG35XXSP library. `observedPlay` names a specific on-device milestone where one has been annotated. A missing milestone means that this edition of the catalog has no documented result there. A completed level, an entire game and a button-profile test are different observations.
- `spProfile` records the real device button, Nokia key and action caption. The English action captions match the guide on the handheld. Edit `Roms/N-Gage/<title>/controls.keys` and run `python render_site.py` to refresh the published table. For a legacy MMC, copy the same profile to `Roms/N-Gage/Keys/<title>.keys`. The player already includes the prepared controls. A blank profile means no individual control sheet has been recorded. Device profiles for analog sticks can be added independently.
- `description`, `genre`, `tag` and `observedPlay` contain English then Russian when present. `mediaSources` records original pages where gameplay can be viewed. Bundled illustrations live under media/. Each gallery retains its source credit. The two modified editions explicitly identify reference gameplay from the base game.

## Reconstructing a card from your own files

For a read-only identification pass, run `python identify.py "path/to/your/folder-or-zip"` with Python 3.9 or later. A folder may hold several games or ZIPs. Every discovered APP gets one JSON line. `known_bytes` matches a recorded digest. A known layout can distinguish identical launcher bytes in different games. When two editions share both the APP and its location, the scanner checks distinctive files beside it. In this collection Red Faction and Blue Faction have identical APPs, but distinct AIF and CFL data. A mixture of known files from competing editions leaves both candidates visible with `mixed_sibling_evidence`. `uid_and_app_name` also recognizes a changed APP with the same E32 UID3 and name. `layout_only` is a weaker suggestion, and `uid_conflict` calls out a known path occupied by a different known UID. This utility reads classic APPs and ZIP members as streams, leaves the input in place and performs no installation. SIS/BLZ extraction and FAT image creation are separate stages.

`card-recipes.json` contains normalization rules, per-game exceptions and known layout variants. Each `card_files` entry identifies an observed relative path on the virtual Nokia E drive and a SHA-256 reference digest. `phone_seed_files` lists initial files on the virtual C drive and is kept separate from E. Preserve an existing save when applying a seed. `apps` lists possible entry points. `uid3` is included when read from the matching E32 file. `launch_observed`, where present, was verified against the boot record of a locally built NGVM MMC. Multiple applications can share a card.

Start by identifying a game within its own root. Normalize wrapper directories and equivalent Symbian path spelling. A match on a reference digest identifies previously seen bytes. An unfamiliar digest calls for checking identity, paths and dependencies. Keep different regional editions separate. If two unequal files compete for the same destination, report the choice to the owner.

`imports` is an observation from the static E32 audit. Each row keeps the caller, scope, lookup context, module name (often including a UID), compact ordinal ranges, audit result and provider if found. `NOT_IN_SNAPSHOT` frequently refers to a module supplied by phone firmware that was absent from the audited directory. `UNREAD_MODULE` records an unknown. `ORDINAL_MISSING` identifies an actual mismatch in the examined provider. An `observed_alternatives` entry records a candidate with a known digest and destination for the named game. A matching UID and all the requested exports still leave runtime behaviour to be tested.

`module-variants.json` records observed DLL and EXE names, digests, byte sizes and available E32 metadata. A missing UID or export count means the audit did not establish it. An export count is separate from checking the individual ordinals. Game files, firmware, programs, DLL bodies and guest saves are supplied privately by their owners.

These manifests describe examined source layouts. The remaining catalog-only titles currently have editorial entries without a normalized card inventory. Installation reports, particular saves, exact test settings and the choice of emulator can affect how far a game gets.

## Contributing

A useful compatibility report identifies the game edition, device, operating system, core version, how it was launched and an observable milestone such as the first controllable level. Identifiers, hashes and requested ordinals can be shared without uploading the underlying files. For controls, identify the action and original Nokia key before suggesting a button or stick on a particular handheld.

For an approved screenshot, the underlying site builder accepts a JSON array with `game` (catalog ID), `file` (relative path), `sha256`, `credit`, `source` and `terms` (HTTPS links). Verify that the terms cover the proposed use before adding an entry. The generator verifies the digest and displays the credit and terms alongside the image. Source and permissions are independent of the language of the guide.
