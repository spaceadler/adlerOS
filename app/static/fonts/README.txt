inter-*.woff2: Inter (Rasmus Andersson, SIL Open Font License: OFL.txt).

jetbrains-mono-nerd-*.woff2: the Terminal's font, JetBrains Mono with Nerd
Fonts' icons (SIL Open Font License: OFL-JetBrainsMono.txt), from Nerd Fonts
v3.5.1's JetBrainsMono.tar.xz
(sha256 04d5e8f903693f9dd13e16f867e994834e681eb3c72c0d337a770dcda09010cf),
cut up with fonttools' pyftsubset:

  regular, bold, italic, bold-italic   JetBrainsMonoNerdFont-<style>.ttf: all
                                       but the icons, and but the characters
                                       terminal.js draws two cells wide
                                       (TERM_WIDE), left to the emoji font.
                                       --layout-features=ccmp,mark,mkmk,locl:
                                       no ligatures, a cell is a character
  icons                                -Regular.ttf, --unicodes=U+E000-F8FF
                                       --no-hinting --layout-features=
  icons-md                             the same, --unicodes=U+F0000-F1FFF
                                       (Material Design's)

It's the "Nerd Font" variant, not "Nerd Font Mono": every icon still takes
one cell, but is drawn bigger, over the space after it.

The icons come from Codicons and Font Awesome (CC BY 4.0), Material Design
Icons (Apache 2.0), Devicons, Font Awesome Extension, Octicons, Seti UI,
Powerline Extra Symbols, Powerline and the IEC power symbols (MIT), Pomicons
and Weather Icons (OFL), and Font Logos, as Nerd Fonts patched them in.
