
# src/run_investigator.py

import asyncio

from src.investigator_agent import InvestigatorAgent


async def main():

    investigator = InvestigatorAgent()

    result = await investigator.investigate_and_print(
        exception_id="105",
        exception_type="LOW_READ_QUALITY",
        observations=(
            "The FASTQ quality assessment indicates poor "
            "read quality. The sample has been flagged "
            "for investigation. Determine what the "
            "available P1 references say about read "
            "quality assessment and possible downstream "
            "implications."
        ),
    )

    return result


if __name__ == "__main__":
    asyncio.run(main())
