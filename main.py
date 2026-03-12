from fastapi import FastAPI

app = FastAPI(title="eCommerce", version="2.0.0")

@app.get("/ping")
def ping():
    return {"message": "Servidor funcionando"}