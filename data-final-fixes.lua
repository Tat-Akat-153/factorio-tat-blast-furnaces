-- Compatibility pass. Nothing here changes vanilla smelting recipes or other
-- machines. It only keeps the independent blast-furnace chain constructible.
local category = data.raw["recipe-category"]["tat-blast-smelting"]
if category then
  category.order = "z[tat-blast-smelting]"
end

for _, recipe_name in pairs(blast_furnace_recipes) do
  local recipe = data.raw.recipe[recipe_name]
  if recipe then
    recipe.enabled = false
    recipe.hidden = false
    recipe.categories = {"tat-blast-smelting"}
    -- Some overhaul libraries replace ingredients with invalid tier items
    -- during data-updates. Restore this mod's explicit batch if an ingredient
    -- disappeared; otherwise retain compatible modded adjustments.
    local valid = true
    for _, ingredient in pairs(recipe.ingredients or {}) do
      if ingredient.type == "item" and not data.raw.item[ingredient.name] then
        valid = false
      end
    end
    if not valid then
      recipe.ingredients = {
        {type = "item", name = "iron-ore", amount = blast_furnace_batch.ore},
        {type = "item", name = "coal", amount = blast_furnace_batch.coal}
      }
    end
  end
end

-- Space Age's molten iron cannot be barreled by design. Do not add barrels or
-- copy this recipe into foundries; the dedicated output boxes are intentional.
for _, tier in ipairs(blast_furnace_tiers) do
  local machine = data.raw["assembling-machine"]["tat-blast-furnace-" .. tier.key]
  if machine then
    machine.crafting_categories = {"tat-blast-smelting"}
  end
end
