MOCK_DATA = [
    {
        "id": "B1",
        "cluster": "heritage",
        "positioning": "Classic luxury — timeless craftsmanship and heritage storytelling",
        "market_segment": "High-net-worth individuals, mature markets",
        "relative_size": "large",
        "culture_style": "formal, tradition-respecting, long-tenure leadership",
    },
    {
        "id": "B2",
        "cluster": "heritage",
        "positioning": "Modern heritage — blending tradition with contemporary relevance",
        "market_segment": "Affluent professionals, Asia-Pacific growth markets",
        "relative_size": "large",
        "culture_style": "structured, brand-proud, design-led",
    },
    {
        "id": "B3",
        "cluster": "contemporary",
        "positioning": "Luxury streetwear — youth culture meets high fashion",
        "market_segment": "Gen Z and millennials, digital-native",
        "relative_size": "medium",
        "culture_style": "fast-moving, trend-driven, flat hierarchy",
    },
    {
        "id": "B4",
        "cluster": "contemporary",
        "positioning": "Minimalist luxury — understated elegance for the discerning buyer",
        "market_segment": "Creative professionals, urban markets",
        "relative_size": "medium",
        "culture_style": "quiet, quality-obsessed, autonomous teams",
    },
    {
        "id": "B5",
        "cluster": "avant_garde",
        "positioning": "Conceptual fashion — art-installation retail, limited drops",
        "market_segment": "Collectors, fashion insiders, niche",
        "relative_size": "small",
        "culture_style": "experimental, designer-centric, unstructured",
    },
    {
        "id": "B6",
        "cluster": "avant_garde",
        "positioning": "Radical craftsmanship — deconstruction and reconstruction of luxury archetypes",
        "market_segment": "Fashion-forward elites, editorial circuit",
        "relative_size": "small",
        "culture_style": "intense, perfectionist, studio-driven",
    },
    {
        "id": "B7",
        "cluster": "contemporary",
        "positioning": "Accessible luxury — bridge category between high fashion and premium",
        "market_segment": "Aspirational luxury buyers, travel retail",
        "relative_size": "medium",
        "culture_style": "commercial, agile, distribution-focused",
    },
    {
        "id": "B8",
        "cluster": "heritage",
        "positioning": "Old-world luxury — exclusive, invitation-only clientele",
        "market_segment": "Ultra-high-net-worth, private client offices",
        "relative_size": "small",
        "culture_style": "secretive, lineage-proud, relationship-driven",
    },
    {
        "id": "B9",
        "cluster": "contemporary",
        "positioning": "Sustainable luxury — eco-conscious materials, circular business model",
        "market_segment": "Values-driven millennials, EU markets",
        "relative_size": "small",
        "culture_style": "mission-driven, transparent, collaborative",
    },
]

CLUSTER_MAP = {
    "heritage": [b for b in MOCK_DATA if b["cluster"] == "heritage"],
    "contemporary": [b for b in MOCK_DATA if b["cluster"] == "contemporary"],
    "avant_garde": [b for b in MOCK_DATA if b["cluster"] == "avant_garde"],
}


def brand_portfolio_summary(focus_area: str, brand_cluster: str | None = None) -> dict:
    valid_areas = {"positioning", "market", "size", "culture_style"}
    if focus_area not in valid_areas:
        return {
            "status": "error",
            "data": [],
            "message": f"Invalid focus_area. Must be one of: {valid_areas}",
            "source": "brand_portfolio_summary",
        }

    candidates = CLUSTER_MAP.get(brand_cluster, MOCK_DATA) if brand_cluster else MOCK_DATA

    result = [
        {
            "id": b["id"],
            "cluster": b["cluster"],
            "positioning": b["positioning"],
            "market_segment": b["market_segment"],
            "relative_size": b["relative_size"],
            "culture_style": b["culture_style"],
        }
        for b in candidates
    ]

    return {
        "status": "success",
        "data": result,
        "source": "brand_portfolio_summary",
    }
