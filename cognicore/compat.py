"""Explicit legacy preset. Generic worlds should pass a WorldDefinition."""

from cognicore.contracts import WorldDefinition


def legacy_world_definition():
    return WorldDefinition(
        id="default",
        name="Legacy world",
        seed=42,
        locations=[
            "Town Hall",
            "Marketplace",
            "Tavern",
            "Blacksmith",
            "Doctor Clinic",
            "Farms",
            "Forest Edge",
            "Merchant Store",
        ],
        default_location="Marketplace",
    )
