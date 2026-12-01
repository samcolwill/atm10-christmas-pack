# How Herobrine Stole Christmas – resource pack

The resource pack for our All the Mods 10 friends' server, **How Herobrine Stole Christmas**. It dresses the North Pole NPCs:

| NPC | How it's done |
|---|---|
| Santa Claus | Nitwit villager with the `biomeswevegone:salem` villager type |
| Mrs Claus | Nitwit villager with the `biomeswevegone:red_rock` villager type |
| The workshop elves and Head Elves Jingle and Holly | Nitwit villagers with the `biomeswevegone:skyris` villager type, shrunk with `generic.scale` |

The costumes are drawn on villager **types** (biome skins) that no villager in the world has, so no real villager job is re-skinned. The vanilla nitwit overlay is made see-through so the costume shows through.

## Download

Grab the zip from the [latest release](https://github.com/samcolwill/atm10-christmas-pack/releases/latest). The server offers it automatically when you join, so you normally don't need to install it yourself.

## Layout

- `pack/`: the resource pack itself (zip its *contents* to build it).
- `tools/make_npc_textures.py`: draws every costume (64×64 villager overlays), rebuilds the zip and renders `preview_npcs.png`.
- `tools/villager_render.py`: a small software renderer of the villager model, used for the previews.
- `tools/png_io.py`: a tiny PNG reader and writer, so no Pillow is needed.
- `tools/make_server_icon_logo.py`: turns the logo into the 64×64 server-list icon.
- `logo.png`, `server-icon.png`, `preview_npcs.png`: the artwork.

`make_npc_textures.py` expects vanilla `villager.png` and `snow.png` in `tools/ref/` (taken from your own Minecraft 1.21.1 client jar; they aren't included here because they're Mojang's files).
