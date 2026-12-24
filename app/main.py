from fastapi import FastAPI

app = FastAPI(title="Health API")


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}
