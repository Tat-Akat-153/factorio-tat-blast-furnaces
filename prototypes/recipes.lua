require("prototypes.settings")

local recipe_subgroup = mods["space-age"] and "vulcanus-processes" or "raw-material"

local common = {
  type = "recipe",
  categories = {"tat-blast-smelting"},
  subgroup = recipe_subgroup,
  energy_required = blast_furnace_batch.time,
  enabled = false,
  auto_recycle = false,
  allow_productivity = true,
  allow_decomposition = false,
  allow_quality = true,
  ingredients = {
    {type = "item", name = "iron-ore", amount = blast_furnace_batch.ore},
    {type = "item", name = "coal", amount = blast_furnace_batch.coal}
  }
}

local plates = table.deepcopy(common)
plates.name = blast_furnace_recipes.plates
plates.icon = "__tat-blast-furnaces__/graphics/icons/recipe-iron-plates.png"
plates.icon_size = 128
plates.order = "z[tat-blast]-a[iron-plates]"
plates.results = {{type = "item", name = "iron-plate", amount = blast_furnace_batch.plates}}
plates.main_product = "iron-plate"
plates.localised_name = {"recipe-name.tat-blast-iron-plates"}
plates.localised_description = {"recipe-description.tat-blast-iron-plates"}
data:extend({plates})

if mods["space-age"] and data.raw.fluid["molten-iron"] then
  local molten = table.deepcopy(common)
  molten.name = blast_furnace_recipes.molten
  molten.icon = "__tat-blast-furnaces__/graphics/icons/recipe-molten-iron.png"
  molten.icon_size = 128
  molten.order = "z[tat-blast]-b[molten-iron]"
  molten.results = {{type = "fluid", name = "molten-iron", amount = blast_furnace_batch.molten}}
  molten.main_product = "molten-iron"
  molten.localised_name = {"recipe-name.tat-blast-molten-iron"}
  molten.localised_description = {"recipe-description.tat-blast-molten-iron"}
  data:extend({molten})
end

for _, tier in ipairs(blast_furnace_tiers) do
  data:extend({
    {
      type = "recipe",
      name = "tat-blast-furnace-" .. tier.key,
      energy_required = 5 + tier.size * 2,
      enabled = false,
      ingredients = tier.ingredients,
      results = {{type = "item", name = "tat-blast-furnace-" .. tier.key, amount = 1}},
      allow_productivity = false,
      auto_recycle = false
    }
  })
end
