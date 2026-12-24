# Evaluation

`questions.csv` holds 56 questions written the way a student would ask them: 48 that the knowledge base can answer (40 English, 6 Hindi, 2 Hinglish) and 8 that Disha should decline. Three are follow-ups that depend on an earlier question.

```bash
python Evaluation/evaluate.py
```

This asks the live chatbot every question, so it needs your API keys and uses quota. Try `--limit 5` first. Results are saved to `Evaluation/results/`.

| Score | Meaning |
|---|---|
| Found the right entry | An expected entry was among those retrieved |
| Correct answer | The answer contains every key fact, such as the exact fee |
| Declined when it should | Disha said it doesn't know instead of inventing an answer |

The key facts check is strict about numbers and spelling, so read the answers marked wrong before trusting the total. It can also pass an answer that adds something false, which is what human ratings are for.

**Human ratings:** give the results file to a few people, have them fill in `human_rating` from 1 to 5, then run `python Evaluation/evaluate.py --summary <file>`.

**Adding questions:** in `key_facts`, `;` separates facts that must all appear and `|` separates accepted spellings. Leave it empty if Disha should decline. The tests check that every expected fact really is in the knowledge base.

## archive/

BLEU, ROUGE and similarity results for the fine-tuned models and the first RAG version. Don't use them to judge how well the models answer new questions:

- All the test rows were also training rows, so the scores mostly measure memorisation.
- The models labelled "Llama 3.2 1B" were trained from `Llama-3.2-3B-Instruct`.
- The notebook labelled r=32 is set to r=16, and its saved output shows the r=16 parameter count.

An earlier "human evaluation" chart was removed because its scores were randomly generated, not collected from people.
