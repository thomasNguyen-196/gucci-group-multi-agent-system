from gucci_sim.agents.base_agent import NPCAgent
from gucci_sim.tools.brand_portfolio import brand_portfolio_summary
from gucci_sim.tools.nda_check import nda_governance_check


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "brand_portfolio_summary",
            "description": "Get brand portfolio data by focus area and optional brand cluster",
            "parameters": {
                "type": "object",
                "properties": {
                    "focus_area": {
                        "type": "string",
                        "enum": ["positioning", "market", "size", "culture_style"],
                        "description": "Aspect of brand data to retrieve",
                    },
                    "brand_cluster": {
                        "type": "string",
                        "enum": ["heritage", "contemporary", "avant_garde"],
                        "description": "Optional cluster filter",
                    },
                },
                "required": ["focus_area"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "nda_governance_check",
            "description": "Check whether a given info_type is allowed or restricted by NDA policy",
            "parameters": {
                "type": "object",
                "properties": {
                    "info_type": {
                        "type": "string",
                        "enum": [
                            "board_discussion",
                            "financial_forecast",
                            "org_change",
                            "strategic_shift",
                            "m_and_a",
                            "brand_specific_data",
                            "competency_framework_status",
                        ],
                        "description": "Type of information to check",
                    }
                },
                "required": ["info_type"],
            },
        },
    },
]

TOOL_MAP = {
    "brand_portfolio_summary": brand_portfolio_summary,
    "nda_governance_check": nda_governance_check,
}


class CEOPersona(NPCAgent):
    def __init__(self):
        super().__init__("ceo")
        for name, fn in TOOL_MAP.items():
            self.register_tool(name, fn)

    def get_tool_schemas(self) -> list[dict]:
        return TOOL_SCHEMAS
