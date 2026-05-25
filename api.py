from fastapi import FastAPI
from pydantic import BaseModel
from agent import Agent

app = FastAPI()
agent = Agent()

class Question(BaseModel):
    question: str

@app.post("/ask")
def ask(body: Question):
    result = agent.run(body.question)
    return {"answer": result}