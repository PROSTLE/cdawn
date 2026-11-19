# Oak tree, version 7

- Source: Gazebo Fuel, Open Robotics, https://fuel.gazebosim.org/1.0/openrobotics/models/oak%20tree/7 (the URI the organisers' `worlds/fragments/roi_forest.sdf` loads), downloaded once on 2026-11-19 for brief B06 step 5.
- Licence: **Creative Commons Zero v1.0 Universal** (public domain dedication), https://creativecommons.org/publicdomain/zero/1.0/ , as stated on the model's Fuel page.
- Author: Louise Poubel (Open Robotics), per the model's `model.config`.
- SHA-256 of the downloaded archive: `ae128176f707b571d2a2a47a1ab6b80596e81d96402501a64f4f28a49543daa5`.
- SHA-256 of `meshes/oak_tree.dae` as read: `b3edcfcf4875d2898103ee841ae6530d251730548c0575de8334d4e96d19bd27`.
- Changed: the Collada mesh is rewritten as `mesh.json` (triangle positions and texture coordinates per material, node scale 0.0254 applied; nothing else) by `tools/console_assets.py`; the textures the model's `model.sdf` names for its branch and bark visuals copied unchanged; `model.config` copied with the author's e-mail address removed.
