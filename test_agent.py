import asyncio

from agent import GreenhouseAgent


async def main():
    agent = GreenhouseAgent()

    response = await agent.run(
        "Show me the current state of the greenhouse."
    )

    print("\nAgent response:")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())