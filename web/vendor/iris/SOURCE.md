# Iris with standoffs (the organisers' aircraft)

- Source: the organisers' `uavsim` repository, `models/iris_with_standoffs/` at commit `a09359a3fa62b0c887f35518f469c857443bebf5`; origin RotorS (ETH Zurich) via ardupilot_gazebo, authors as in `model.config` and `NOTICE.md`.
- Licence: **LGPL-3.0** (`LICENSE`, the organisers' copy; their `NOTICE.md` beside it).
- SHA-256 of `meshes/iris.dae` as read: `697956cfc0fe608afc52a0f688de50354b89e5201056451cf6bb767de8f46323`; of `model.sdf`: `2c4e8ccf4385f329af905cce1cbceff96656da4ace9353c0ec6ca09df3c442d0`.
- Changed (a modified version under the same licence): the body mesh reduced from 261030 to 10759 triangles by vertex clustering in 8 mm cells, the propellers in 4 mm cells, written as `mesh.json` with the rotor and leg poses and colours read from `model.sdf`, by `tools/console_assets.py`; `model.config` copied with author e-mail addresses removed.
