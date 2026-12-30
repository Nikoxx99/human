# Human

A 3D atlas of the human body that runs in the browser: over 3,000 structures to spin, peel layer by layer, slice, pull apart and zoom, from the skin down to a single muscle fiber.

**[human.nicodelatam.com](https://human.nicodelatam.com)** · [female body](https://human.nicodelatam.com/female/) · [en español](https://human.nicodelatam.com/es/)

[![Human](sitio/public/card.png)](https://human.nicodelatam.com)

Everything is written in [Blood](https://blood-lang.org): state, camera, renderer, interface, site generator, edge worker and the synthesizer that plays the sound. It compiles to WebAssembly (about 350 KB for the app, 28 KB for the audio) on top of [blood-web](https://github.com/anomalyco/blood-web), extended here with WebGL2 deferred rendering and audio.

## What is inside

- **Two bodies**, male and female, that swap in place and keep the camera, the layers and the tools.
- **Eleven layers**, from skeleton to hair: 3,107 pieces and 1,868 names in the male body, 3,111 and 1,873 in the female, in English, Spanish and Latin, with origin, insertion, nerve and action for the muscles.
- **Materials without textures.** Muscle fibers, bone pores, skin relief and vessels are computed in the shader from the direction of the tissue, so they hold up at any distance.
- **Six microscope samples** in 3D: muscle, bone, skin, nerve, artery and lung.
- **Light that settles.** The image is fluid while it moves and gathers up to 72 frames of soft shadow and sky light when it rests.
- **Sound made on the spot**: heart, breath, and a different touch for bone, muscle, organ or skin. There are no audio files.

## Build

You need Blood 0.0.23, Node 22 with pnpm, Python 3 and `clang`/`lld`. On Windows the compiler runs inside WSL.

```sh
pnpm install --frozen-lockfile
bash scripts/build.sh     # leaves the site in dist/
node scripts/servir.mjs   # http://127.0.0.1:4317
bash scripts/blood.sh run "test audio"
pnpm run publicar         # Cloudflare Workers
```

| Folder | Contents |
|---|---|
| `app/` | main island: state, camera, rendering, interface; shaders in `app/glsl/` |
| `audio/` | synthesizer that runs in the AudioWorklet |
| `sitio/`, `borde/` | static site generator and Cloudflare worker |
| `assets/datos/` | the compiled model, ready to serve |
| `pipeline/` | how the model is made from the source atlases ([steps](pipeline/README.md)) |
| `arte/` | share card and icon |

## License and credits

Human is made by [Nicolas Echeverry](https://nicodelatam.com/en/). The model and the code are published under [CC BY-SA 4.0](LICENSE).

- The anatomy starts from **[Z-Anatomy](https://www.z-anatomy.com/)**, by Gauthier Kervyn and contributors (CC BY-SA 4.0), based on **[BodyParts3D](https://lifesciencedb.jp/bp3d/)**, © The Database Center for Life Science. The kidneys come from BodyParts3D 4.0.
- It was modified: subdivided and cleaned geometry, fiber directions, rebuilt skin with relief and pigment, hair, garment, ambient occlusion, microscope samples, and names and descriptions in English and Spanish. The kidneys and inner ear of Z-Anatomy are not included, since they come from non-commercial models.
- The female body reshapes that anatomy with proportions from **[MakeHuman](https://www.makehumancommunity.org/)** (CC0). The mammary gland comes from the **[Human Reference Atlas](https://humanatlas.io/3d-reference-library)** 3D Reference Library (HuBMAP), by Kristen Browne, Heidi Schlehlein and colleagues, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), here simplified, filled out and fitted between muscle and skin. Uterus, uterine tubes, ovaries, vagina, their ligaments and vessels were modeled for this atlas.
- `vendor/blood-web` is © Anomaly, under the [MIT license](vendor/blood-web/LICENSE).
- [OpenMono](sitio/public/fuentes/OpenMono-OFL.txt) and [Anton](sitio/public/fuentes/Anton-OFL.txt) are under the SIL Open Font License 1.1.

Educational material. It does not replace an assessment by a health professional.
