from agent import Agent
import anthropic
def main():
    agent = Agent()
    print("F1 Strategy Agent ready.")
    print("Type 'exit' to quit.\n")
    
    while True:
        question = input("Ask a question: ")
        if question.lower() == "exit":
            break
        result = agent.run(question)
        print(f"\n{result}\n")

if __name__ == "__main__":
    main()