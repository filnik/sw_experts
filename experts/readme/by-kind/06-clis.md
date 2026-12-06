# What does a CLI README owe a terminal user?

> **Category** · By kind | **Stack** · Command-line tools, shell plugins, terminal UIs | **Lifetime** · Every release

## Profile

A CLI user wants to see the tool run, copy one install command and try the first command in under a minute. The strongest CLI READMEs show output, not logos: a screenshot or recording of the terminal, a comparison table with the commands used, and the first command to run.

| Element | What the studied READMEs do | Examples |
|---|---|---|
| Definition | One paragraph with the defaults that matter | [ripgrep](../gallery/ripgrep.md): respects gitignore, skips hidden and binary files |
| Proof | Terminal screenshot, GIF, asciinema, or benchmark | [bat](../gallery/bat.md) per feature, [lazygit](../gallery/lazygit.md) per feature, [zsh-autosuggestions](../gallery/zsh-autosuggestions.md) recording, [uv](../gallery/uv.md) chart |
| Install | One-liner per platform, other channels collapsed or linked | [Ollama](../gallery/ollama.md), [Starship](../gallery/starship.md) |
| First command | A runnable line right after install | [Ollama](../gallery/ollama.md), [Starship](../gallery/starship.md) step 2 |
| Highlights | Four to ten bold-lead bullets | [fzf](../gallery/fzf.md), [Starship](../gallery/starship.md), [uv](../gallery/uv.md) |
| Reference | A link to the guide, man page or docs site | [ripgrep](../gallery/ripgrep.md), [Ollama](../gallery/ollama.md) |

## Patterns

**Bad ❌** An install matrix for 25 systems sits above the first example.

~~~markdown
## Installation
### Arch  ### Alpine  ### Debian  ### Fedora  ### Gentoo  ### Nix  ...
~~~

**Good ✅** One line for the common path, the rest collapsed.

~~~markdown
## Installation
    brew install tool          # macOS and Linux
    curl -fsSL https://example.com/install.sh | sh

<details><summary>Other systems</summary>

| System | Command |
|---|---|
| Arch | `pacman -S tool` |

</details>

## Quick start
    tool init
    tool run --demo
~~~

## What great CLI READMEs do

**They define the tool by its defaults.** [ripgrep](../gallery/ripgrep.md)'s first paragraph says what it searches and what it skips; [bat](../gallery/bat.md) says it is a cat clone and that when piped it falls back to plain output. A reader who knows the old tool needs exactly this.

**They show real output.** [bat](../gallery/bat.md) gives each headline feature its own heading and image. [lazygit](../gallery/lazygit.md) gives each feature a short animated demo. [zsh-autosuggestions](../gallery/zsh-autosuggestions.md) links a terminal recording. [fzf](../gallery/fzf.md) and [Starship](../gallery/starship.md) float a preview image beside the pitch. Use a recording tool such as asciinema or a GIF recorder rather than a static screenshot for interactive tools. [makeareadme](../gallery/makeareadme.md) names ttygif and asciinema.

**They back speed claims with a table that shows the command.** [ripgrep](../gallery/ripgrep.md)'s table lists each tool, the exact command, the line count, the time and the ratio, states the machine and warns that one benchmark is never enough. [uv](../gallery/uv.md) captions its chart with the measured case (warm cache). Without the command column, a claim cannot be reproduced.

**They collapse the install matrix.** [Starship](../gallery/starship.md) puts one `<details>` block per OS and a three-step flow (install, hook the shell, configure). [lazygit](../gallery/lazygit.md) and [bat](../gallery/bat.md) list a dozen or more package managers inline, so install dominates the file. Better: one or two common paths inline and the full matrix in docs, with a packaging badge such as Repology to show where it is packaged ([ripgrep](../gallery/ripgrep.md), [Starship](../gallery/starship.md), [LocalSend](../gallery/localsend.md)).

**They give the first command.** [Ollama](../gallery/ollama.md) ends its install with a Get started section: type the command, launch an integration, run a model, in three short blocks, then a REST example. [Starship](../gallery/starship.md) makes the shell hook step 2.

**They say when not to use it, and what else exists.** [ripgrep](../gallery/ripgrep.md) has a section for it; [bat](../gallery/bat.md) links an alternatives page and lists four goals.

**They show integrations as recipes.** [bat](../gallery/bat.md) gives copy-paste lines for fzf, find, ripgrep, git, man and others, which is where users discover value.

**They keep configuration in the docs.** [zsh-autosuggestions](../gallery/zsh-autosuggestions.md) has a heading per variable with one worked example; once past about ten options, move it to a file or docs site as [Starship](../gallery/starship.md) does.

## Shell and platform notes

- Mark which command is run as root, and avoid piping curl to sh without saying what the script does and offering a manual path ([Ollama](../gallery/ollama.md) offers both).
- Show how to uninstall, and how to find the config file.
- List shell completions and the shells supported.
- Put required fonts or terminal features in a Prerequisites line ([Starship](../gallery/starship.md) for fonts).

## How to check

### Static

Count lines from top to first runnable command. List every install channel and decide whether it is common. Check that each benchmark shows its command and environment. Run [RM-32](../playbook/12-checklist.md#rm-32) and [RM-34](../playbook/12-checklist.md#rm-34).

### Dynamic

In a clean container or user account, copy the first install command and the first usage command from the README. Compare the output with the screenshot or recording. Re-run any benchmark and see if the ratio holds.

## How to apply

Use the CLI skeleton in the [procedure](../playbook/11-procedure.md#skeletons). Keep the README to install, first command, a few examples, link to docs. Move man-page-length option lists out ([what to move out](../cross-cutting/08-what-to-move-out.md)). If the tool ships a GUI, treat that part with the [macOS app guide](05-macos-desktop-apps.md).

## Resources

- [ripgrep README](https://github.com/BurntSushi/ripgrep#readme) · [bat README](https://github.com/sharkdp/bat#readme) · [Starship README](https://github.com/starship/starship#readme) · [asciinema](https://asciinema.org)
- [libraries](07-libraries.md) · [gallery index](../gallery/00-index.md)

## Playbook checks

[RM-05](../playbook/12-checklist.md#rm-05) · [RM-22](../playbook/12-checklist.md#rm-22) · [RM-32](../playbook/12-checklist.md#rm-32) · [RM-34](../playbook/12-checklist.md#rm-34)
