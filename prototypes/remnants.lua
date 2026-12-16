local metrics = require("prototypes.sprite-metrics")

for _, tier in ipairs(blast_furnace_tiers) do
  local sprite = metrics[tier.key]
  local half = tier.size / 2
  data:extend({
    {
      type = "corpse",
      name = "tat-blast-furnace-" .. tier.key .. "-remnants",
      icon = "__tat-blast-furnaces__/graphics/icons/furnace-" .. tier.key .. ".png",
      icon_size = 128,
      flags = {"placeable-neutral", "building-direction-8-way", "not-on-map"},
      hidden_in_factoriopedia = true,
      subgroup = "smelting-machine-remnants",
      order = "z[tat-blast]-" .. tier.order,
      selection_box = {{-half, -half}, {half, half}},
      tile_width = tier.size,
      tile_height = tier.size,
      selectable_in_game = false,
      time_before_removed = 60 * 60 * 15,
      expires = false,
      final_render_layer = "remnants",
      remove_on_tile_placement = false,
      animation = {
        filename = "__tat-blast-furnaces__/graphics/entity/furnace-" .. tier.key .. "-remnants.png",
        line_length = 1,
        width = sprite.width,
        height = sprite.height,
        direction_count = 1,
        shift = sprite.shift,
        scale = 0.5
      }
    }
  })

  data.raw["assembling-machine"]["tat-blast-furnace-" .. tier.key].corpse =
    "tat-blast-furnace-" .. tier.key .. "-remnants"
end
