# Epta

A small agent skill for explaining complex text in plain language.

Epta preserves the original structure, meaning, and important details. It explains unfamiliar terms, makes implied steps clear, and uses short everyday analogies when helpful. Missing context is flagged instead of invented.

## Usage

Ask your agent to use Epta with text you want explained, or ask it to simplify its previous response:

- "Explain this simply."
- "Make your previous explanation clearer."
- "Explain this in plain language."

The skill responds in the language of the source content unless you request another language.

## Examples and evaluations

See the [English evaluation guide](evals/README.md) for before-and-after examples, 10 test conversations, and a controlled comparison runner. The examples show the intended behavior; measured model results are not included yet.

## Files

- [SKILL.md](SKILL.md): the complete skill instructions.
- [version.json](version.json): version and description metadata.
- [evals/](evals/README.md): evaluation cases, example answers, scoring criteria, and a model adapter runner.

To use it with an agent that supports `SKILL.md` skills, place this repository's files in a skill directory named `epta` and follow that agent's skill-loading instructions.
