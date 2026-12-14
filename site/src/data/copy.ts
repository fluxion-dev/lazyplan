export const COPY = {
  hero: {
    badge: "Plan tracker for the terminal",
    title: ["Plan.", "Dispatch.", "Prove."],
    intro:
      "One local plan shared by you and your agents. Review the draft, dispatch the lanes, each criterion keeps its proof.",
  },
  story: {
    eyebrow: "The loop",
    title: "One plan. Lanes. Proof.",
    intro:
      "You and your agent share the same rows: plans, milestones, tasks, and criteria. A plan starts as a draft you annotate before it becomes the plan of record. Dispatch turns milestones into lanes, each lane ends with evidence on the criterion it proves.",
  },
  features: {
    eyebrow: "What you get",
    title: "Every row is a workspace.",
    intro:
      "The plan tree is the spine. Lanes, claims, sessions, evidence, and git proof hang off it. The work stays in one place.",
  },
  firstRun: {
    eyebrow: "First run",
    title: "A wizard, not a config file.",
    intro:
      "The first launch runs setup. Choose where plans live, which agents receive the skill, and how hooks behave. Nothing is written until you review and apply.",
    points: [
      {
        title: "Placement",
        description:
          "The home database follows every checkout. Repo placement keeps the journal with the work.",
      },
      {
        title: "Agents and hooks",
        description:
          "Detected hosts get the skill and managed profiles. Hooks record sessions, inject the active plan, and check commits and stops.",
      },
      {
        title: "Models and effort",
        description:
          "Each host maps fast, standard, and deep tiers to its own models. Roles can add effort where the host exposes it.",
      },
      {
        title: "Review, then apply",
        description:
          "The last step lists every file setup writes, refreshes, or removes. Apply runs the same writer as lpui setup.",
      },
    ],
  },
  practice: {
    eyebrow: "Ways to work",
    title: "Solo, paired, or parallel.",
    intro:
      "Start with one agent and one task. Add lanes when work can run side by side, and give each role the model it needs.",
  },
  dispatch: {
    eyebrow: "Lanes and dispatch",
    title: "Milestones are lanes. Lanes run in waves.",
    intro:
      "lpui dispatch --plan P prints the waves, capacity, worktree commands, and start commands for each ready task. You run them; lazyplan keeps the journal.",
    beats: [
      {
        title: "Declare the shape",
        description:
          "A plan sets dispatch mode and agent cap. Each milestone names a wave and role. Tasks inherit the lane's work.",
      },
      {
        title: "Register the worktrees",
        description:
          "Dispatch prints one git worktree command per lane and the matching register call. lazyplan never creates or removes a checkout.",
      },
      {
        title: "Start one worker per task",
        description:
          "A lane holds one doing task. Parallel agents cannot race the same row. Claims, touch-points, and expiry guard the files.",
      },
      {
        title: "Integrate in a later wave",
        description:
          "The integrator lane merges the finished work and runs the combined gates before the plan closes.",
      },
    ],
  },
  proof: {
    eyebrow: "Proof, not promises",
    title: "The work leaves a trail.",
    intro:
      "Criteria, evidence, questions, and approvals live beside the work, not in a chat log. Follow a task into the commit, the file, and the pull request.",
  },
  gallery: {
    eyebrow: "Screenshots",
    title: "The app, in use.",
    intro:
      "Deterministic captures from fixture plans: first run, the shell, draft review, dispatch, and the proof trail.",
  },
  workflow: {
    eyebrow: "How it works",
    title: "Plan, dispatch, prove.",
    steps: [
      {
        number: "01",
        title: "Plan with an agent",
        description:
          "Interview the work: why, scope, acceptance criteria, and ordered slices. Your agent writes the rows. Annotate the draft and save your notes. The agent revises, promotion waits until notes close.",
      },
      {
        number: "02",
        title: "Dispatch the lanes",
        description:
          "Milestones become lanes in waves. Dispatch prints capacity, worktree commands, and the next command for each ready task.",
      },
      {
        number: "03",
        title: "Keep the proof",
        description:
          "Evidence, commits, and pull requests attach to the criterion they prove. Finish with trace, lint, and audit.",
      },
    ],
  },
  faq: {
    eyebrow: "FAQ",
    title: "Questions, answered.",
    intro: "Setup, agents, lanes, and where your data lives.",
  },
  install: {
    eyebrow: "Install",
    title: "Get the plan into your terminal.",
    intro: "Pick uv or pipx. Python 3.11+. Linux, macOS, Windows.",
  },
  cta: {
    title: "Bring your plan into focus.",
    intro: "One plan for you and your agents, with the proof attached.",
  },
} as const
