# Pine Tree, version 6

- Source: Gazebo Fuel, Open Robotics, https://fuel.gazebosim.org/1.0/openrobotics/models/pine%20tree/6 (the URI the organisers' `worlds/fragments/roi_forest.sdf` loads), downloaded once on 2026-11-19 for brief B06 step 5.
- Licence: **Creative Commons Zero v1.0 Universal** (public domain dedication), https://creativecommons.org/publicdomain/zero/1.0/ , as stated on the model's Fuel page.
- Author: Louise Poubel (Open Robotics), per the model's `model.config`.
- SHA-256 of the downloaded archive: `d436a44229321314e79e4c2ba709dc926e833a5b5d90d16c5d085c2a74576e25`.
- SHA-256 of `meshes/pine_tree.dae` as read: `59ed97a15067ff158d2e165f651bb71756ebbe8261146672e0cce085eb1e99c4`.
- Changed: the Collada mesh is rewritten as `mesh.json` (triangle positions and texture coordinates per material, node scale 0.0254 applied; nothing else) by `tools/console_assets.py`; the textures the model's `model.sdf` names for its branch and bark visuals copied unchanged; `model.config` copied with the author's e-mail address removed.
