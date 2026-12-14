export type FaqItem = Readonly<{ question: string; answer: string }>

export const FAQ: readonly FaqItem[] = [
  {
    question: "What is lazyplan?",
    answer:
      "A local plan your coding agents can read and write. Plans, milestones, tasks, and criteria live in one SQLite journal. The trail from each criterion to its commits and pull requests stays attached.",
  },
  {
    question: "What happens on first run?",
    answer:
      "lpui detects your agents, offers the setup wizard, and creates the plan store. The wizard asks where plans live, which agents receive the skill, how hooks behave, and which models each role uses. It lists every file it will write before anything is applied. Reopen it with lpui setup or press S in the screen.",
  },
  {
    question: "How does draft review work?",
    answer:
      "An agent can add a plan as a draft. Focus a block and leave a comment, question, or change request. Saving wakes the agent. It revises against the notes and answers each one. Promotion creates the plan tree only when no annotation is open.",
  },
  {
    question: "Where did the toasts go?",
    answer:
      "Ordinary notices land in a session log with time and source. Press L to read it, scroll it, clear it, or copy a line. Only the startup notice and the once-per-version update notice interrupt. Warnings and errors badge the taskbar until you open the log.",
  },
  {
    question: "Do I need more than one agent?",
    answer:
      "No. One agent can plan and execute. When you add workers, milestones become lanes and lpui dispatch --plan P prints the waves, worktree commands, and the next command for each ready task.",
  },
  {
    question: "How do parallel lanes avoid collisions?",
    answer:
      "A lane holds one doing task at a time. Claims carry a lease with expiry. Touch-points name the files a task expects. Parallel plans require a lane cap and an integrator lane in a later wave.",
  },
  {
    question: "Does it work with my coding agent?",
    answer:
      "Yes. Setup detects OpenCode, Claude Code, Codex, Cursor, Gemini CLI, and Copilot. Any agent that can run a command can use the CLI or the MCP server.",
  },
  {
    question: "Where is my data stored?",
    answer:
      "In a local SQLite database: home directory by default, or inside the repo when setup chooses repo placement. No account, no cloud. Export or import any time.",
  },
  {
    question: "How do updates work?",
    answer:
      "The taskbar shows the running version. When the cache knows a newer release it adds an arrow. Click the badge or press U to download and verify a wheel that applies on the next launch. lpui upgrade does the same from the shell.",
  },
  {
    question: "Does it run on Windows, macOS, and Linux?",
    answer: "Yes. Linux, macOS, and Windows. The plan stays local on all three.",
  },
]
