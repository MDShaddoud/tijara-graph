from fastapi import FastAPI

app = FastAPI(title='Tijara-Graph API', version='0.1.0')

@app.get("/health")
def health():
    return {'status' : 'ok' }


@app.get('/info')
def info():
    return{
        "service" : "tijara-graph",
        "version" : app.version,
        "stage" : "skeleton",
        "principle" : "AI Explains, Model Deicde, A human signs off",
    }