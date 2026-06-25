import uvicorn
from google.adk.cli.fast_api import get_fast_api_app

# Create the FastAPI server serving the custom compliance dashboard frontend
app = get_fast_api_app(
    agents_dir="safecart_compliance",
    web=True,
    web_assets_dir="frontend",
)

if __name__ == "__main__":
    print("Launching SafeCart Custom UI Compliance Dashboard on http://127.0.0.1:18081...")
    uvicorn.run(app, host="127.0.0.1", port=18081)
