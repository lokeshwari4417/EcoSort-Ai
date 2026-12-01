"""Local Smart Disposal Recommendation Engine for EcoSort AI."""
from typing import Dict, List, Optional

DISPOSAL_GUIDE_DATA: Dict[str, Dict] = {
    "Plastic": {
        "category": "Plastic",
        "recyclability": "Conditionally Recyclable (Check Resin Code)",
        "recyclable_status": "recyclable",
        "description": (
            "Synthetic polymer packaging and containers such as bottles, jugs, "
            "and rigid food tubs. Recyclability varies by resin type (PET #1 and "
            "HDPE #2 are most widely accepted)."
        ),
        "common_examples": [
            "Water and soda bottles (PET #1)",
            "Milk jugs and detergent bottles (HDPE #2)",
            "Yogurt cups and rigid food containers",
            "Clean plastic caps and lids",
        ],
        "preparation_instructions": [
            "Empty all remaining liquid or food residue.",
            "Rinse containers lightly where required by local guidelines.",
            "Flatten bottles to save bin space and reattach caps if accepted locally.",
            "Keep flexible plastic films and bags out of curbside bins unless specified.",
        ],
        "disposal_instructions": [
            "Place clean, dry rigid plastics into the designated plastic or mixed recycling bin.",
            "Separate non-recyclable multi-layer plastics (e.g., chip bags) into residual waste.",
            "Follow your local municipal recycling rules for numbered resin codes.",
        ],
        "environmental_impact": (
            "Conventional plastics can persist in landfills and waterways for hundreds "
            "of years, fragmenting into microplastics. Recycling PET and HDPE reduces "
            "virgin petroleum demand and lowers manufacturing emissions."
        ),
        "reuse_possibilities": [
            "Repurpose sturdy jars and tubs for dry pantry or hardware storage.",
            "Use clean bottles as seedling planters or drip-watering spouts.",
        ],
        "eco_tips": [
            "Switch to a reusable water bottle and cloth shopping bags.",
            "Choose products packaged in glass, aluminum, or minimal cardboard when available.",
        ],
    },
    "Paper": {
        "category": "Paper",
        "recyclability": "Highly Recyclable (When Clean & Dry)",
        "recyclable_status": "recyclable",
        "description": (
            "Wood-pulp fiber products including office paper, newspapers, magazines, "
            "and paperboard sleeves. Clean paper fibers can be repulped multiple times."
        ),
        "common_examples": [
            "Office and printer paper",
            "Newspapers, flyers, and magazines",
            "Envelopes and paper bags",
            "Clean cereal and pasta paperboard boxes",
        ],
        "preparation_instructions": [
            "Keep paper completely dry and free from food grease or oil.",
            "Remove plastic windows, heavy tape, or metal binders when practical.",
            "Separate heavily soiled paper (such as greasy napkins) from clean paper.",
        ],
        "disposal_instructions": [
            "Place clean, dry paper in the paper or mixed recycling stream.",
            "Dispose of wet, oily, or food-contaminated paper in compost (if uncoated) or general waste.",
            "Check local guidelines for shredded paper, which often needs to be bagged.",
        ],
        "environmental_impact": (
            "Recycling paper reduces deforestation, saves water and energy compared to "
            "virgin pulp production, and prevents methane emissions from paper decomposing "
            "anaerobically in landfills."
        ),
        "reuse_possibilities": [
            "Use single-sided printed sheets as scratch paper or note pads.",
            "Shred clean uncoated paper as carbon-rich 'brown' bedding for home compost.",
        ],
        "eco_tips": [
            "Print double-sided and opt for digital receipts and statements.",
            "Buy recycled-content paper products to support the circular fiber market.",
        ],
    },
    "Cardboard": {
        "category": "Cardboard",
        "recyclability": "Highly Recyclable",
        "recyclable_status": "recyclable",
        "description": (
            "Corrugated shipping boxes and thick multi-layer paperboard. Corrugated "
            "cardboard has long, strong fibers that are in high demand for recycling."
        ),
        "common_examples": [
            "Corrugated delivery and shipping boxes",
            "Moving cartons and packaging inserts",
            "Thick shoeboxes and beverage carriers",
        ],
        "preparation_instructions": [
            "Break down and flatten all boxes completely to save collection space.",
            "Remove packing peanuts, bubble wrap, and excess plastic tape.",
            "Keep cardboard dry; remove grease-soaked sections (e.g., oily pizza box bottoms).",
        ],
        "disposal_instructions": [
            "Place flattened, clean cardboard in the cardboard/paper recycling bin.",
            "Bundle oversized boxes neatly if required by local curbside collection.",
            "Compost or discard heavily food-soiled sections in residual waste.",
        ],
        "environmental_impact": (
            "Recycling one ton of corrugated cardboard saves significant trees, water, "
            "and landfill volume, while cutting energy use compared to manufacturing new board."
        ),
        "reuse_possibilities": [
            "Reuse sturdy shipping boxes for storage, moving, or returns.",
            "Use plain brown cardboard as weed-suppressing mulch in garden beds.",
        ],
        "eco_tips": [
            "Consolidate online orders to minimize shipping packaging.",
            "Keep a few flat boxes on hand for future moves or donations.",
        ],
    },
    "Metal": {
        "category": "Metal",
        "recyclability": "Infinitely Recyclable",
        "recyclable_status": "recyclable",
        "description": (
            "Ferrous and non-ferrous metal containers such as aluminum beverage cans, "
            "steel food tins, and clean foil. Metals can be melted and reformed without "
            "losing structural quality."
        ),
        "common_examples": [
            "Aluminum soda and sparkling water cans",
            "Steel and tin food cans (soup, beans, pet food)",
            "Clean aluminum foil and pie trays",
            "Metal jar lids",
        ],
        "preparation_instructions": [
            "Empty and lightly rinse food cans to prevent odors and pests.",
            "Leave labels on if acceptable locally; tuck sharp lids inside cans safely.",
            "Roll clean aluminum foil into a ball (at least golf-ball size) so sorting machines catch it.",
        ],
        "disposal_instructions": [
            "Place clean metal cans and containers in the metal/mixed recycling bin.",
            "Handle sharp or jagged edges carefully.",
            "Take scrap metal, pressurized canisters, or electronics to dedicated drop-off centers.",
        ],
        "environmental_impact": (
            "Recycling aluminum uses up to 95% less energy than producing new aluminum "
            "from bauxite ore, dramatically cutting greenhouse gas emissions and mining waste."
        ),
        "reuse_possibilities": [
            "Use clean tin cans as desk organizers, utensil holders, or herb planters.",
            "Reuse clean glass jar metal lids with matching jars.",
        ],
        "eco_tips": [
            "Choose aluminum cans over single-use plastic bottles when possible.",
            "Never put pressurized aerosol cans or batteries in standard recycling without checking local rules.",
        ],
    },
    "Glass": {
        "category": "Glass",
        "recyclability": "100% Recyclable (Container Glass)",
        "recyclable_status": "recyclable",
        "description": (
            "Rigid glass bottles and jars used for beverages, sauces, and condiments. "
            "Container glass can be recycled endlessly without loss of purity."
        ),
        "common_examples": [
            "Beverage bottles (clear, green, amber)",
            "Pasta sauce, jam, and pickle jars",
            "Cosmetic and condiment glass bottles",
        ],
        "preparation_instructions": [
            "Empty and rinse bottles and jars.",
            "Remove metal or plastic lids and recycle them separately if required.",
            "Do not mix window glass, mirrors, ceramics, or Pyrex with container glass.",
        ],
        "disposal_instructions": [
            "Place intact glass containers into the glass or mixed recycling bin.",
            "Wrap broken glass securely in newspaper or a puncture-proof box and dispose of per local safety rules.",
            "Use designated glass bottle banks if curbside glass collection is unavailable.",
        ],
        "environmental_impact": (
            "Using recycled glass cullet lowers furnace melting temperatures, saving "
            "energy and reducing the extraction of virgin silica sand."
        ),
        "reuse_possibilities": [
            "Reuse glass jars for bulk dry goods, leftovers, or homemade preserves.",
            "Use decorative bottles as flower vases.",
        ],
        "eco_tips": [
            "Buy pantry staples in reusable glass jars.",
            "Keep broken glass out of recycling streams to protect sanitation workers.",
        ],
    },
    "Organic": {
        "category": "Organic",
        "recyclability": "Compostable / Biodegradable",
        "recyclable_status": "compostable",
        "description": (
            "Biodegradable plant and food matter including fruit and vegetable scraps, "
            "coffee grounds, yard trimmings, and leaves."
        ),
        "common_examples": [
            "Fruit and vegetable peels and cores",
            "Coffee grounds, tea leaves, and eggshells",
            "Garden trimmings, leaves, and plant waste",
            "Stale bread and grain scraps",
        ],
        "preparation_instructions": [
            "Separate food scraps from all plastic packaging, stickers, and twist ties.",
            "Avoid mixing plastic bags, foil, or synthetic materials into compostable waste.",
            "Chop bulky yard trimmings or large rinds to speed up decomposition.",
        ],
        "disposal_instructions": [
            "Place organic scraps in a home compost bin, worm bin, or municipal green/organics bin.",
            "Follow local rules regarding meat, dairy, and oils (often accepted in industrial composting, not home bins).",
        ],
        "environmental_impact": (
            "When organic waste is buried in landfills, it decomposes without oxygen and "
            "releases methane, a potent greenhouse gas. Composting turns it into nutrient-rich soil."
        ),
        "reuse_possibilities": [
            "Turn kitchen and yard scraps into fertile garden compost.",
            "Save vegetable trimmings in the freezer to make homemade vegetable broth.",
        ],
        "eco_tips": [
            "Plan meals and store produce properly to reduce avoidable food waste.",
            "Use a small countertop compost caddy with a charcoal filter to keep scraps tidy.",
        ],
    },
    "General Trash": {
        "category": "General Trash",
        "recyclability": "Generally Non-Recyclable (Residual Waste)",
        "recyclable_status": "residual",
        "description": (
            "Mixed, multi-material, or contaminated items that cannot be economically "
            "or technically recycled in standard municipal streams."
        ),
        "common_examples": [
            "Multi-layer snack wrappers and chip bags",
            "Heavily soiled tissues, diapers, or hygiene items",
            "Broken ceramics, foam packaging, and composite items",
            "Worn-out textiles or mixed-material trash",
        ],
        "preparation_instructions": [
            "Double-check whether any detachable part (like a cardboard sleeve or metal cap) can be recycled.",
            "Keep hazardous items (batteries, electronics, chemicals) out of general trash.",
            "Bag loose residual waste securely to prevent litter during collection.",
        ],
        "disposal_instructions": [
            "Place non-recyclable items in the general/residual waste bin.",
            "Do not 'wish-cycle' contaminated or composite items into recycling bins, as they can spoil whole batches.",
            "Donate usable textiles or take damaged textiles to specialized textile recycling drop-offs when available.",
        ],
        "environmental_impact": (
            "Residual waste goes to landfills or waste-to-energy facilities. Minimizing "
            "single-use composite items directly reduces landfill volume and resource depletion."
        ),
        "reuse_possibilities": [
            "Repair broken household items instead of discarding them immediately.",
            "Repurpose worn cotton textiles as cleaning rags.",
        ],
        "eco_tips": [
            "Avoid single-use multi-layer packaging when reusable or mono-material options exist.",
            "Check local municipal guides for special drop-off programs (e-waste, batteries, textiles).",
        ],
    },
}


def get_all_disposal_guides() -> List[Dict]:
    """Return all category disposal guides in canonical order."""
    return list(DISPOSAL_GUIDE_DATA.values())


def get_disposal_guide_for_category(category: str) -> Optional[Dict]:
    """Return the disposal guide for a specific category name (case-insensitive)."""
    if not category:
        return None
    for key, value in DISPOSAL_GUIDE_DATA.items():
        if key.lower() == category.strip().lower():
            return value
    return None
