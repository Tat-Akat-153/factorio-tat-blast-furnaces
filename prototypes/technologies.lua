require("prototypes.settings")

local function unlock(recipe)
  return {type = "unlock-recipe", recipe = recipe}
end

for index, tier in pairs(blast_furnace_tiers) do
  local effects = {unlock("tat-blast-furnace-" .. tier.key)}
  if index == 1 then
    table.insert(effects, unlock(blast_furnace_recipes.plates))
    if mods["space-age"] then
      table.insert(effects, unlock(blast_furnace_recipes.molten))
    end
  end

  local prerequisites = table.deepcopy(tier.prerequisites)
  if index > 1 then
    table.insert(prerequisites, "tat-blast-furnace-" .. (index - 1))
  end

  data:extend({
    {
      type = "technology",
      name = "tat-blast-furnace-" .. index,
      icon = "__tat-blast-furnaces__/graphics/technology/blast-furnace-" .. index .. ".png",
      icon_size = 256,
      order = "d[blast-furnace]-" .. tier.order,
      effects = effects,
      prerequisites = prerequisites,
      unit = {
        count = tier.research_count,
        ingredients = tier.packs,
        time = tier.research_time
      }
    }
  })
end
