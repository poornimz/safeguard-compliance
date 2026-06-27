import uvicorn
from google.adk.cli.fast_api import get_fast_api_app
from fastapi.staticfiles import StaticFiles

# Create the FastAPI server
app = get_fast_api_app(
    agents_dir="safecart_compliance",
    web=True,
)

# Mutate app.router.routes to remove default Angular UI
app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") not in ("/dev-ui", "/dev-ui/")]

# Mount our custom frontend
app.mount(
    "/dev-ui/",
    StaticFiles(directory="frontend", html=True, follow_symlink=True),
    name="static",
)

if __name__ == "__main__":
    print("Launching SafeCart Custom UI Compliance Dashboard on http://127.0.0.1:18081...")
    uvicorn.run(app, host="127.0.0.1", port=18081)
