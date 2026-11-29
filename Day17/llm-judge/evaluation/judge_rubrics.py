FAITHFULNESS_RUBRIC = """
Evaluate whether the generated answer is supported
by the retrieved context.

Score from 1 to 5:

5 = Every factual claim is supported by the context.
4 = Nearly all claims are supported; only a minor
    unsupported detail exists.
3 = Some important claims are unsupported.
2 = Most claims are unsupported or contradict context.
1 = The answer is largely fabricated or contradictory.

Rules:
- Use ONLY the retrieved context.
- Do not use general knowledge.
- Identify unsupported factual claims.
- Penalize invented dates, amounts, names and regulations.
- A justified abstention should receive a high score.
"""

CORRECTNESS_RUBRIC = """
Evaluate whether the generated answer correctly
answers the question compared with the verified
reference answer.

Score from 1 to 5:

5 = Fully correct and complete.
4 = Correct with minor omissions or imprecision.
3 = Partially correct with important omissions.
2 = Mostly incorrect.
1 = Completely incorrect, irrelevant or contradictory.

Rules:
- Accept valid paraphrasing.
- Do not require exact wording.
- Penalize incorrect regulatory details.
- Do not reward unsupported extra claims.
- For unanswerable questions, a justified abstention
  is considered correct.
"""