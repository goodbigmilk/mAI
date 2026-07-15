# mAi

A minimal software engineering agent project.

## Structure

- `src/mai/agents`: agent control flow
- `src/mai/environments`: action execution
- `src/mai/models`: language model interface and implementations
- `src/mai/run`: entry points
- `src/mai/config`: dataclass config
- `src/mai/prompts`: prompt templates
- `tests`: focused tests for the minimal loop

## Next steps

1. Implement the model call in `src/mai/models/model.py`
2. Refine the prompt in `src/mai/prompts/default.jinja2`
3. Expand the agent loop only after the minimal path is working
