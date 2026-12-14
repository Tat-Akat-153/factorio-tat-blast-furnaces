require("prototypes.settings")

local sprite_metrics = require("prototypes.sprite-metrics")
local item_sounds = require("__base__.prototypes.item_sounds")
local hit_effects = require("__base__.prototypes.entity.hit-effects")

local function pipe_connections_for(tier)
  local connections = {}
  local edge = -(tier.size / 2 - 0.5)
  if tier.key == "small" then
    connections[1] = {0, edge}
  elseif tier.key == "medium" then
    connections[1] = {-1, edge}
    connections[2] = {1, edge}
  else
    connections[1] = {-2, edge}
    connections[2] = {0, edge}
    connections[3] = {2, edge}
  end
  return connections
end

local function make_fluid_box(tier, position)
  return {
    production_type = "output",
    volume = tier.fluid_volume,
    pipe_covers = pipecoverspictures(),
    pipe_connections = {
      {
        flow_direction = "output",
        direction = defines.direction.north,
        position = position
      }
    },
    secondary_draw_orders = {north = -1}
  }
end

local function animation_layer(tier, suffix, frame_count, line_length, animation_speed, glow)
  local metrics = sprite_metrics[tier.key]
  local layer = {
    filename = "__tat-blast-furnaces__/graphics/entity/furnace-" .. tier.key .. "-" .. suffix .. ".png",
    priority = "high",
    width = metrics.width,
    height = metrics.height,
    shift = metrics.shift,
    scale = 0.5,
    frame_count = frame_count or 1,
    line_length = frame_count and frame_count > 1 and (line_length or 4) or nil,
    animation_speed = animation_speed or 0.5
  }
  if glow then
    layer.draw_as_glow = true
    layer.blend_mode = "additive"
  end
  return layer
end

for _, tier in pairs(blast_furnace_tiers) do
  local metrics = sprite_metrics[tier.key]
  local collision_half = tier.size / 2 - 0.2
  local selection_half = tier.size / 2
  local fluid_boxes = {}

  for _, position in pairs(pipe_connections_for(tier)) do
    table.insert(fluid_boxes, make_fluid_box(tier, position))
  end

  local entity = {
    type = "assembling-machine",
    name = "tat-blast-furnace-" .. tier.key,
    icon = "__tat-blast-furnaces__/graphics/icons/furnace-" .. tier.key .. ".png",
    icon_size = 128,
    flags = {"placeable-neutral", "placeable-player", "player-creation"},
    minable = {mining_time = 0.3 + tier.size * 0.15, result = "tat-blast-furnace-" .. tier.key},
    fast_replaceable_group = "tat-blast-furnace-" .. tier.key,
    max_health = tier.health,
    corpse = "electric-furnace-remnants",
    dying_explosion = "electric-furnace-explosion",
    impact_category = "metal",
    damaged_trigger_effect = hit_effects.entity(),
    resistances = {
      {type = "fire", percent = 100},
      {type = "explosion", percent = tier.key == "large" and 45 or 25},
      {type = "impact", percent = tier.key == "large" and 40 or 20}
    },
    collision_box = {{-collision_half, -collision_half}, {collision_half, collision_half}},
    selection_box = {{-selection_half, -selection_half}, {selection_half, selection_half}},
    drawing_box_vertical_extension = 1.5 + tier.size * 0.45,
    alert_icon_shift = {0, -0.6},
    icon_draw_specification = {scale = tier.key == "large" and 1.6 or 1, shift = {0, -0.25}},
    icons_positioning = {
      {
        inventory_index = defines.inventory.crafter_modules,
        shift = {0, selection_half * 0.55}
      }
    },
    circuit_wire_max_distance = assembling_machine_circuit_wire_max_distance,
    circuit_connector = circuit_connector_definitions["electric-furnace"],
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
    perceived_performance = {minimum = 0.25, maximum = 20},
    fluid_boxes = fluid_boxes,
    fluid_boxes_off_when_no_fluid_recipe = true,
    graphics_set = {
      animation = {
        layers = {
          animation_layer(tier, "shadow"),
          animation_layer(tier, "base")
        }
      },
      working_visualisations = {
        {
          fadeout = true,
          animation = animation_layer(tier, "glow", 8, 4, 0.45, true)
        },
        {
          fadeout = true,
          animation = animation_layer(tier, "machinery", 8, 4, 0.65, false)
        },
        {
          fadeout = true,
          constant_speed = true,
          animation = animation_layer(tier, "smoke", 16, 4, 0.32, false)
        }
      }
    },
    working_sound = {
      sound = {
        filename = "__base__/sound/electric-furnace.ogg",
        volume = tier.key == "small" and 0.58 or (tier.key == "medium" and 0.72 or 0.86),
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
      icon = "__tat-blast-furnaces__/graphics/icons/furnace-" .. tier.key .. ".png",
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
    data.raw.item["tat-blast-furnace-" .. tier.key].default_import_location = "nauvis"
  end
end
