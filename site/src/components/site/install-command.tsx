"use client"

import { useState } from "react"
import { Check, Copy, Terminal } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { COPY, INSTALL_COMMANDS } from "@/data/site"

import { Section } from "./section"

function legacyCopy(text: string): boolean {
  const area = document.createElement("textarea")
  area.value = text
  area.setAttribute("readonly", "")
  area.style.position = "absolute"
  area.style.left = "-9999px"
  document.body.appendChild(area)
  area.select()
  try {
    return document.execCommand("copy")
  } catch {
    return false
  } finally {
    document.body.removeChild(area)
  }
}

type InstallCommand = (typeof INSTALL_COMMANDS)[number]

export function InstallCommand() {
  const [copied, setCopied] = useState<InstallCommand["label"] | "">("")
  const [status, setStatus] = useState("")

  async function copyCommand(item: InstallCommand) {
    let ok = false
    if (window.isSecureContext && navigator.clipboard) {
      try {
        await navigator.clipboard.writeText(item.command)
        ok = true
      } catch {
        ok = legacyCopy(item.command)
      }
    } else {
      ok = legacyCopy(item.command)
    }

    setCopied(ok ? item.label : "")
    setStatus(
      ok
        ? "Copied to clipboard."
        : "Copy failed — select the command and copy it manually."
    )
    window.setTimeout(() => {
      setCopied("")
      setStatus("")
    }, 2000)
  }

  return (
    <Section
      id="install"
      padded={false}
      className="max-w-4xl pb-20 text-center md:pb-28"
    >
      <p className="mb-3 font-mono text-xs font-semibold tracking-[0.18em] text-accent-soft uppercase">
        {COPY.install.eyebrow}
      </p>
      <h2 className="mb-4 text-3xl leading-headline font-bold tracking-headline text-foreground md:text-4xl">
        {COPY.install.title}
      </h2>
      <p className="mb-8 text-lg text-muted-foreground">
        {COPY.install.intro}
      </p>

      <Card className="relative mx-auto max-w-lg overflow-hidden border-border bg-card text-left">
        <div aria-hidden="true" className="absolute inset-x-0 top-0 h-0.5 bg-primary" />
        <CardContent className="flex flex-col gap-3">
          {INSTALL_COMMANDS.map((item) => (
            <div key={item.label} className="flex items-center gap-2">
              <Terminal
                className="size-5 shrink-0 text-accent-soft"
                aria-hidden="true"
              />
              <span className="w-10 shrink-0 font-mono text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                {item.label}
              </span>
              <code
                id={`install-cmd-${item.label}`}
                className="min-w-0 flex-1 truncate font-mono text-sm text-foreground"
              >
                {item.command}
              </code>
              <Button
                id={`install-copy-${item.label}`}
                type="button"
                size="default"
                onClick={() => copyCommand(item)}
              >
                {copied === item.label ? <Check /> : <Copy />}
                {copied === item.label ? "Copied" : "Copy"}
              </Button>
            </div>
          ))}
        </CardContent>
      </Card>
      <p className="mt-4 text-sm text-muted-foreground">
        Pick one — uv or pipx. Both install the same release into an isolated
        environment and update with <code className="font-mono text-foreground">lpui upgrade</code>.
      </p>
      <span
        id="install-copy-status"
        role="status"
        aria-live="polite"
        className="mt-2 block min-h-5 text-sm text-accent-soft"
      >
        {status}
      </span>
      <p className="mt-2 text-sm text-muted-foreground">
        Then run <code className="font-mono text-foreground">lpui</code>. The
        first launch creates the plan store and offers the setup wizard.
      </p>
    </Section>
  )
}
