import { Maximize2 } from "lucide-react"
import { cn } from "cn"

import type { Screen } from "@/data/site"

type ScreenshotFrameProps = Readonly<{
  screen: Screen
  onOpen: () => void
  className?: string
}>

export function ScreenshotFrame({
  screen,
  onOpen,
  className,
}: ScreenshotFrameProps) {
  return (
    <figure className={cn("m-0", className)}>
      <button
        type="button"
        data-zoom
        aria-haspopup="dialog"
        aria-label={`Open the ${screen.name.replaceAll("-", " ")} screenshot`}
        onClick={onOpen}
        className="group relative block w-full cursor-zoom-in text-left outline-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
      >
        <picture>
          <source srcSet={`./screens/${screen.file}.webp`} type="image/webp" />
          <img
            src={`./screens/${screen.file}.png`}
            width={screen.width}
            height={screen.height}
            loading="lazy"
            decoding="async"
            alt={screen.alt}
            className="block h-auto w-full border border-border transition duration-150 group-hover:brightness-110 group-focus-visible:brightness-110"
          />
        </picture>
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 flex items-end justify-end bg-black/40 p-3 opacity-0 transition duration-200 group-hover:opacity-100 group-focus-visible:opacity-100"
        >
          <span className="inline-flex items-center gap-1.5 border border-white/15 bg-background px-2.5 py-1 font-mono text-xs tracking-wide text-foreground uppercase">
            <Maximize2 className="size-3" />
            Open
          </span>
        </div>
      </button>
      <figcaption className="mt-2 text-sm text-muted-foreground">
        {screen.caption}
      </figcaption>
    </figure>
  )
}
