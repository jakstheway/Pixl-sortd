<div align="center">

<img src="assets/logo.svg" alt="Pixl™-Sortd" width="420" />

# Pixl™-Sortd for open-weight models & other agents

</div>

Pixl™-Sortd is a plain [Agent Skill](https://agentskills.io): Markdown instructions plus Python
scripts. Nothing in it needs Claude. Any agent that can **run shell commands** and **read files**
can use it, including agents driven by local open-weight models.

## What your setup needs

| Need | Why | Options |
|---|---|---|
| An agent that runs commands | the skill runs `ingest.py`, `analyze.py`, `sort.py` | OpenCode, Codex CLI, Gemini CLI, Goose, Cline / Roo Code, Continue, Aider, Open Interpreter |
| A model that follows multi-step instructions | the skill is ~8 steps | 14B+ recommended: Qwen3, Qwen2.5-Coder 32B, Llama 3.3 70B, DeepSeek V3, GLM, Kimi, gpt-oss |
| Eyes (one of these two) | sorting needs someone to look at the frames | **A.** a vision model in your agent (Qwen2.5-VL / Qwen3-VL, Gemma 3, Llama 4, Mistral Small 3.x) or **B.** `caption.py` with a local vision model, so a text-only model can label from text |
| Python 3.9+ and Node 18+ | scripts + Remotion engine | installed by `install.sh` |

## 1. Install

**Any agent, one command** (uses the open [skills CLI](https://github.com/vercel-labs/skills)):

```bash
npx skills add jakstheway/Pixl-sortd
```

**Or with our installer**, which knows each agent's skills folder:

```bash
git clone https://github.com/jakstheway/Pixl-sortd.git && cd Pixl-sortd
bash tools/install_skill.sh --agent opencode     # codex, gemini, goose, cline, roo, continue, cursor, windsurf, generic
```

Both copy the two skills. Our installer also runs `install.sh` (Python deps + Remotion) right away; with `npx skills` the skill runs it on first use.

**Agent doesn't support skills?** Clone the repo and tell the agent:

> Read AGENTS.md and follow it to sort the footage in ~/Downloads/shoot.zip

## 2. Give it eyes

### A. Your model can see images

Nothing extra. The agent opens the contact sheets in `analysis/sheets/` as SKILL.md says.

### B. Your model is text-only: use `caption.py`

Run a small local vision model next to your main model. It writes one line of JSON per shot
(subject, setting, people, shot size, angle, text on screen, quality).

```bash
# Ollama
ollama pull qwen2.5vl:7b
python3 skills/pixl-sortd/scripts/caption.py -w ./pixl-job --model qwen2.5vl:7b

# LM Studio / vLLM / llama.cpp server / Jan / LocalAI (OpenAI-compatible)
python3 skills/pixl-sortd/scripts/caption.py -w ./pixl-job --provider openai \
    --base-url http://localhost:1234/v1 --model <your-vision-model>
```

Your agent then labels from `analysis/captions.json`. Footage never leaves your machine while
`--base-url` is localhost (the default).

## 3. Run it

Say to your agent:

```text
Use the pixl-sortd skill to sort the footage in ~/Downloads/shoot.zip
```

## Tips for smaller models (7B–14B)

- Ask for one step at a time: "run ingest", then "run analyze", then "label the first 20 clips".
- Point it to just the domain file you need: "use references/taxonomy/food-beverage.md".
- Keep jobs under ~100 clips per run. Re-running is safe: ids and labels are kept.
- If its `labels.json` is malformed, `sort.py` says which id is wrong. Paste that back to the model.

## Check it worked

```bash
cat ./pixl-job/SORTED/_index/TREE.md
```
