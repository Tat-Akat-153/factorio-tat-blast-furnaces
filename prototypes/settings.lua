-- Central balance table. crafting_speed is directly the multiplier relative
-- to the stone furnace's 1x smelting speed.
blast_furnace_tiers = {
  {
    key = "small",
    order = "a",
    speed = 2,
    energy = "360kW",
    drain = "12kW",
    pollution = 4,
    health = 450,
    size = 3,
    modules = 2,
    fluid_volume = 500,
    pipe_offsets = {0},
    circuit_offset = {0.39, -0.34},
    craft_time = 16,
    research_count = 120,
    research_time = 30,
    prerequisites = {"advanced-material-processing", "electronics"},
    packs = {
      {"automation-science-pack", 1},
      {"logistic-science-pack", 1}
    },
    ingredients = {
      {type = "item", name = "steel-plate", amount = 20},
      {type = "item", name = "stone-brick", amount = 30},
      {type = "item", name = "iron-gear-wheel", amount = 20},
      {type = "item", name = "electronic-circuit", amount = 10}
    }
  },
  {
    key = "medium",
    order = "b",
    speed = 16,
    energy = "2400kW",
    drain = "40kW",
    pollution = 16,
    health = 1100,
    size = 5,
    modules = 3,
    fluid_volume = 1250,
    pipe_offsets = {-1, 1},
    circuit_offset = {0.57, 0.42},
    craft_time = 2,
    research_count = 350,
    research_time = 45,
    prerequisites = {"advanced-material-processing-2", "electric-engine"},
    packs = {
      {"automation-science-pack", 1},
      {"logistic-science-pack", 1},
      {"chemical-science-pack", 1}
    },
    ingredients = {
      {type = "item", name = "electric-furnace", amount = 4},
      {type = "item", name = "steel-plate", amount = 60},
      {type = "item", name = "refined-concrete", amount = 40},
      {type = "item", name = "electric-engine-unit", amount = 20},
      {type = "item", name = "advanced-circuit", amount = 20}
    }
  },
  {
    key = "large",
    order = "c",
    speed = 128,
    energy = "16000kW",
    drain = "120kW",
    pollution = 48,
    health = 2800,
    size = 7,
    modules = 4,
    fluid_volume = 2500,
    pipe_offsets = {-2, 0, 2},
    circuit_offset = {0.76, 1.17},
    craft_time = 0.25,
    research_count = 1000,
    research_time = 60,
    prerequisites = {"production-science-pack", "utility-science-pack", "electric-engine"},
    packs = {
      {"automation-science-pack", 1},
      {"logistic-science-pack", 1},
      {"chemical-science-pack", 1},
      {"production-science-pack", 1},
      {"utility-science-pack", 1}
    },
    ingredients = {
      {type = "item", name = "tat-blast-furnace-medium", amount = 4},
      {type = "item", name = "refined-concrete", amount = 150},
      {type = "item", name = "low-density-structure", amount = 40},
      {type = "item", name = "processing-unit", amount = 40},
      {type = "item", name = "electric-engine-unit", amount = 60}
    }
  }
}

blast_furnace_recipes = {
  plates = "tat-blast-iron-plates",
  molten = "tat-blast-molten-iron"
}

-- The common batch is deliberately large enough for the 128x machine to
-- remain visible: 10 ore + 1 coal -> 10 plates or 100 molten iron in 32 s at 1x.
blast_furnace_batch = {
  ore = 10,
  coal = 1,
  plates = 10,
  molten = 100,
  time = 32
}
