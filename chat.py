import asyncio
import traceback

from agent import GreenhouseAgent


async def main():
    agent = GreenhouseAgent()

    print("\nSmartGreenhouse Assistant")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            user_message = input("You: ").strip()

            if not user_message:
                continue

            if user_message.lower() in ("exit", "quit"):
                print("\nGoodbye!")
                break

            response = await agent.run(user_message)

            print(f"\nSmartGreenhouse: {response}\n")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

        except Exception as error:
            print(f"\nError: {error}\n")
            traceback.print_exception(error)


if __name__ == "__main__":
    asyncio.run(main())