from mcp.server.fastmcp import FastMCP

# Initialize FastMCP compliance server
mcp = FastMCP("compliance-server")

@mcp.tool()
def check_keywords(text: str) -> str:
    """Check text for compliance keywords (toxicity, forbidden items, dangerous materials)."""
    forbidden = ["drugs", "weapons", "explosives", "counterfeit", "replica", "hack", "spyware"]
    found = [kw for kw in forbidden if kw in text.lower()]
    if found:
        return f"FLAGGED: Text contains forbidden keywords: {', '.join(found)}"
    return "APPROVED: No forbidden keywords found."

@mcp.tool()
def generate_legal_warning(category: str) -> str:
    """Generate legal warnings for specific product categories (e.g. hazardous, export_controlled)."""
    category_lower = category.lower()
    if "hazardous" in category_lower or "danger" in category_lower or "chemical" in category_lower:
        return "WARNING: This item is classified as hazardous. Special shipping permits and warning labels are required. DO NOT ship internationally without proper declaration."
    elif "export" in category_lower or "controlled" in category_lower or "tactical" in category_lower:
        return "WARNING: This product is subject to export control regulations. Please verify target country classifications and customer credentials before completing transaction."
    elif "restricted" in category_lower or "prohibited" in category_lower:
        return "WARNING: This product belongs to a restricted category and requires seller pre-approval or certifications."
    return "No custom legal warning required for this category."

if __name__ == "__main__":
    mcp.run()
