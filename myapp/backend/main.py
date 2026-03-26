import uvicorn
from fastapi import FastAPI

from myapp.backend.routers.link_routher import router as link_router


app = FastAPI()
app.include_router(link_router)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
