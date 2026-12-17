require("prototypes.settings")

local function unlock(recipe)
  return {type = "unlock-recipe", recipe = recipe}
end

local function exists_technology(name)
  return data.raw.technology and data.raw.technology[name] ~= nil
end

for index, tier in ipairs(blast_furnace_tiers) do
  local effects = {unlock("tat-blast-furnace-" .. tier.key)}
  if index == 1 then
    table.insert(effects, unlock(blast_furnace_recipes.plates))
    if mods["space-age"] and data.raw.recipe[blast_furnace_recipes.molten] then
      table.insert(effects, unlock(blast_furnace_recipes.molten))
    end
  end

  local prerequisites = {}
  local candidates = table.deepcopy(tier.prerequisites)
  if index > 1 then
    table.insert(candidates, 1, "tat-blast-furnace-" .. (index - 1))
  end
  for _, prerequisite in ipairs(candidates) do
    -- Unknown prerequisites can occur in heavily trimmed overhaul packs.
    -- Dropping only the missing link keeps this tree loadable; our own tier
    -- prerequisite is always retained because it is created below in order.
    if prerequisite:find("^tat%-blast%-furnace%-") or exists_technology(prerequisite) then
      local duplicate = false
      for _, existing in ipairs(prerequisites) do
        if existing == prerequisite then
          duplicate = true
          break
        end
      end
      if not duplicate then
        prerequisites[#prerequisites + 1] = prerequisite
      end
    end
  end

  local packs = {}
  for _, pack in ipairs(tier.packs) do
    if (data.raw.tool and data.raw.tool[pack[1]]) or data.raw.item[pack[1]] then
      packs[#packs + 1] = pack
    end
  end
  if #packs == 0 then
    packs = {{"automation-science-pack", 1}}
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
        ingredients = packs,
        time = tier.research_time
      }
    }
  })
end
