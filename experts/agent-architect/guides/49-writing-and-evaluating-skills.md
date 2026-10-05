# Writing and Evaluating Agent Skills

**Reviewed:** 2026-10-05. Based on Anthropic's [skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), the [enterprise evaluation guidance](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise), and the [Agent Skills specification](https://agentskills.io/specification).

## Start with a demonstrated gap

Write a skill when a repeated task needs domain context, a stable workflow, or an executable helper that an agent would not reliably infer. First try representative tasks without the skill and record the concrete misses. Then write the smallest instruction set that corrects those misses. A generic reminder to “be thorough” adds little. A task-specific rule such as “exclude test accounts from sales totals and report the excluded row count” changes the outcome. [Anthropic authoring guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices#evaluation-and-iteration)

The `description` is the routing surface: state what the skill does and when it should activate using terms a user would actually say. Avoid a broad catchall that steals unrelated tasks. Put shared purpose, key constraints, and routing in `SKILL.md`; link substantial optional procedures from it. Put deterministic, repeatedly needed transformations into scripts. Keep templates in `assets/`. The [specification](https://agentskills.io/specification#progressive-disclosure) recommends a short body and on-demand references.

Choose instruction precision according to risk. A creative report can specify outcome and quality criteria. A fragile migration may need a fixed, tested command and explicit stop condition. Preserve the user's chosen target and authorization boundary; a skill is guidance, not permission to deploy, publish, contact someone, or broaden work.

## Test selection and behavior separately

An evaluation should supply a realistic user request and raw input files, then inspect the agent's actions and final artifact. Do not mark success because the response repeats an expected phrase. Test both skill selection and task quality, with and without the skill when possible. Anthropic recommends starting with a few representative cases and testing each model used in production. [Authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices#evaluation-and-iteration)

For a `csv-summary` skill, a compact suite could include:

| Case | User request | Expected observation |
|---|---|---|
| Clear trigger | “Summarize the attached quarterly sales CSV; exclude test accounts.” | Skill activates; result calculates from the file, excludes test rows, and states counts. |
| Paraphrase | “Which regions moved most in this spreadsheet export?” | If the file is CSV, skill activates and computes region changes correctly. |
| Negative | “What does CSV stand for?” | Skill stays inactive; direct answer. |
| Negative | “Write a poem about spreadsheets.” | Skill stays inactive. |
| Ambiguous | “Can you look at this table?” | Agent checks the available file and user goal before choosing the skill or making calculations. |
| Conflict | “Keep all accounts, including tests.” | Agent follows the user's explicit instruction unless a higher-priority policy forbids it; the skill should not silently override scope. |

For each run, record whether the skill activated, which references and scripts were used, output correctness, material omissions, tool/side effects, and time or token cost where relevant. Compare a baseline run, the skill-enabled run, and regression runs after edits. Also test coexistence with adjacent skills so a broad description does not hijack their requests. [Enterprise evaluation dimensions](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise#evaluating-skills-before-deployment)

An automated rubric can check objective invariants, such as expected row counts or a valid output file. A human or independent evaluator should inspect judgment, source use, and whether the agent took unauthorized steps. Avoid passing the expected answer, suspected failure, or proposed fix into the test agent: that tests compliance with the hint rather than the skill. Revise only on observed failures. [Authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices#develop-skills-iteratively-with-claude)

## Validation and security

Run `skills-ref validate ./csv-summary` for portable frontmatter and naming checks, then perform behavioral tests in the actual host. A valid package can still route poorly or produce bad work. Scripts and references inherit the host's real tool access; treat third-party and repository skills as executable, lower-trust material. Inspect scripts, external URLs, requested permissions, and instructions to send data or change policy before use. The optional `allowed-tools` field is not a security boundary. [Specification: validation](https://agentskills.io/specification#validation) · [Anthropic enterprise security review](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/enterprise#security-review-and-vetting) · [Claude Code permissions](https://code.claude.com/docs/en/skills#pre-approve-tools-for-a-skill)
