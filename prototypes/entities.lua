require("prototypes.settings")

local sprite_metrics = require("prototypes.sprite-metrics")
local item_sounds = require("__base__.prototypes.item_sounds")
local hit_effects = require("__base__.prototypes.entity.hit-effects")

local MOD = "__tat-blast-furnaces__"

local function sprite(tier, suffix, frames, columns, speed, glow, shadow)
  local metrics = sprite_metrics[tier.key]
  local layer = {
    filename = MOD .. "/graphics/entity/furnace-" .. tier.key .. "-" .. suffix .. ".png",
    priority = "high",
    width = metrics.width,
    height = metrics.height,
    shift = metrics.shift,
    scale = 0.5,
    frame_count = frames or 1,
    line_length = frames and frames > 1 and (columns or 4) or 1,
    animation_speed = speed or 0.5
  }
  if glow then
    layer.draw_as_glow = true
    layer.blend_mode = "additive"
  end
  if shadow then
    layer.draw_as_shadow = true
  end
  return layer
end

for index, tier in ipairs(blast_furnace_tiers) do
  local half = tier.size / 2
  local collision_half = half - 0.3
  local selection_half = half
  local fluid_boxes = {}

  if mods["space-age"] then
    local connections = {}
    for _, x in ipairs(tier.pipe_offsets) do
      connections[#connections + 1] = {
        flow_direction = "output",
        direction = defines.direction.north,
        position = {x, -(half - 0.5)}
      }
    end
    fluid_boxes[1] = {
      production_type = "output",
      -- One physical box may have several north connections. This keeps all
      -- outlets on the same recipe and avoids multiple fluid inventories.
      volume = tier.fluid_volume,
      filter = "molten-iron",
      -- The custom model has its own ducts. Empty directional pipe art
      -- avoids overlaying assembler parts on the firing doors; actual pipes
      -- and standard covers still render at each connection position.
      pipe_picture = util.empty_sprite(),
      pipe_covers = pipecoverspictures(),
      always_draw_covers = false,
      pipe_connections = connections,
      secondary_draw_orders = {north = -1}
    }
  end

  local circuit = table.deepcopy(circuit_connector_definitions["assembling-machine"])
  -- circuit_offset is the desired main connector shift in tiles. Preserve
  -- the template's per-layer shadow/LED offsets while translating all parts.
  local ox = tier.circuit_offset[1] - 0.75
  local oy = tier.circuit_offset[2] - 0.8125
  local function move_position(position)
    if type(position) == "table" and position[1] and position[2] then
      position[1] = position[1] + ox
      position[2] = position[2] + oy
    end
  end
  for _, variation in ipairs(circuit) do
    for _, layer in pairs(variation.sprites or {}) do
      if type(layer) == "table" and layer.shift then
        move_position(layer.shift)
      end
    end
    move_position(variation.blue_led_light_offset)
    move_position(variation.red_green_led_light_offset)
    for _, point in pairs(variation.points or {}) do
      for _, kind in pairs({"wire", "shadow"}) do
        if point[kind] then
          for _, color in pairs(point[kind]) do
            move_position(color)
          end
        end
      end
    end
  end

  local entity = {
    type = "assembling-machine",
    name = "tat-blast-furnace-" .. tier.key,
    icon = MOD .. "/graphics/icons/furnace-" .. tier.key .. ".png",
    icon_size = 128,
    flags = {"placeable-neutral", "placeable-player", "player-creation"},
    minable = {mining_time = 0.3 + tier.size * 0.15, result = "tat-blast-furnace-" .. tier.key},
    -- Different footprints cannot be next_upgrade targets in Factorio 2.1.
    -- The shared fast-replacement group still permits same-size replacements.
    fast_replaceable_group = "tat-blast-furnaces",
    max_health = tier.health,
    corpse = "tat-blast-furnace-" .. tier.key .. "-remnants",
    dying_explosion = "electric-furnace-explosion",
    impact_category = "metal-large",
    damaged_trigger_effect = hit_effects.entity(),
    resistances = {
      {type = "fire", percent = 100},
      {type = "explosion", percent = tier.key == "large" and 45 or 25},
      {type = "impact", percent = tier.key == "large" and 40 or 20}
    },
    collision_box = {{-collision_half, -collision_half}, {collision_half, collision_half}},
    selection_box = {{-selection_half, -selection_half}, {selection_half, selection_half}},
    drawing_box_vertical_extension = 5 + tier.size * 1.1,
    alert_icon_shift = {0, -0.8},
    icon_draw_specification = {scale = index == 3 and 1.8 or (index == 2 and 1.3 or 1), shift = {0, -0.35}},
    icons_positioning = {
      {
        inventory_index = defines.inventory.crafter_modules,
        shift = {0, selection_half * 0.58},
        max_icons_per_row = tier.modules
      }
    },
    circuit_wire_max_distance = assembling_machine_circuit_wire_max_distance,
    circuit_connector = circuit,
    crafting_categories = {"tat-blast-smelting"},
    crafting_speed = tier.speed,
    animation_random_start_frame = true,
    energy_usage = tier.energy,
    energy_source = {
      type = "electric",
      usage_priority = "secondary-input",
      drain = tier.drain,
      emissions_per_minute = {pollution = tier.pollution}
    },
    module_slots = tier.modules,
    allowed_effects = {"consumption", "speed", "productivity", "pollution", "quality"},
    perceived_performance = {minimum = 0.25, maximum = 32},
    fluid_boxes = fluid_boxes,
    fluid_boxes_off_when_no_fluid_recipe = true,
    graphics_set = {
      animation = {
        layers = {
          sprite(tier, "shadow", 1, 1, 1, false, true),
          sprite(tier, "base")
        }
      },
      working_visualisations = {
        {
          fadeout = true,
          effect = "flicker",
          animation = sprite(tier, "glow", 8, 4, 0.55, true)
        },
        {
          fadeout = true,
          animation = sprite(tier, "machinery", 8, 4, 0.7)
        },
        {
          fadeout = true,
          constant_speed = true,
          render_layer = "wires",
          animation = sprite(tier, "smoke", 16, 4, 0.32)
        }
      },
      water_reflection = {
        pictures = {
          filename = MOD .. "/graphics/entity/furnace-reflection.png",
          width = 24,
          height = 24,
          shift = {0, 2},
          variation_count = 1,
          scale = tier.size * 1.2
        },
        rotate = false,
        orientation_to_variation = false
      }
    },
    working_sound = {
      sound = {
        filename = "__base__/sound/electric-furnace.ogg",
        volume = tier.key == "small" and 0.58 or (tier.key == "medium" and 0.72 or 0.86),
        modifiers = volume_multiplier("main-menu", 1.8),
        audible_distance_modifier = 0.45 + tier.size * 0.07,
        advanced_volume_control = {attenuation = "exponential"}
      },
      max_sounds_per_prototype = tier.key == "large" and 4 or 2,
      fade_in_ticks = 8,
      fade_out_ticks = 24
    },
    open_sound = {filename = "__base__/sound/machine-open.ogg", volume = 0.65},
    close_sound = {filename = "__base__/sound/machine-close.ogg", volume = 0.65}
  }

  if mods["space-age"] then
    entity.heating_energy = (tier.size * 100) .. "kW"
  end

  data:extend({entity})

  data:extend({
    {
      type = "item",
      name = "tat-blast-furnace-" .. tier.key,
      icon = MOD .. "/graphics/icons/furnace-" .. tier.key .. ".png",
      icon_size = 128,
      subgroup = "smelting-machine",
      order = "d[tat-blast-furnace]-" .. tier.order .. "[" .. tier.key .. "]",
      place_result = entity.name,
      stack_size = tier.key == "small" and 50 or (tier.key == "medium" and 20 or 10),
      inventory_move_sound = item_sounds.metal_large_inventory_move,
      pick_sound = item_sounds.metal_large_inventory_pickup,
      drop_sound = item_sounds.metal_large_inventory_move,
      weight = tier.size * tier.size * 2 * kg
    }
  })
  if mods["space-age"] then
    data.raw.item[entity.name].default_import_location = "nauvis"
  end
end
