-- Keep the custom category limited to our machines, while retaining compatibility
-- with mods that add their own blast-furnace recipes after data.lua.
local category = data.raw["recipe-category"]["tat-blast-smelting"]
if category then
  category.order = "z[tat-blast-smelting]"
end

-- Some overhaul mods hide or remove the legacy direct iron-plate recipe under
-- Space Age. Our independent coal reduction recipe must remain researchable.
local plates = data.raw.recipe["tat-blast-iron-plates"]
if plates then
  plates.enabled = false
  plates.hidden = false
end

local molten = data.raw.recipe["tat-blast-molten-iron"]
if molten then
  molten.enabled = false
  molten.hidden = false
end
