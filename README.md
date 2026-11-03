# Epta

A small agent skill for explaining complex text in plain language.

Epta preserves the original structure, meaning, and important details. It explains unfamiliar terms, makes implied steps clear, and uses short everyday analogies when helpful. Missing context is flagged instead of invented.

## Usage

Ask your agent to use Epta with text you want explained, or ask it to simplify its previous response:

- "Explain this simply."
- "Make your previous explanation clearer."
- "Explain this in plain language."

The skill responds in the language of the source content unless you request another language.

## Files

- [SKILL.md](SKILL.md): the complete skill instructions.
- [version.json](version.json): version and description metadata.

To use it with an agent that supports `SKILL.md` skills, place this repository's files in a skill directory named `epta` and follow that agent's skill-loading instructions.
