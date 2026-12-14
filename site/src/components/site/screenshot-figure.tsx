import { cn } from "cn"

import type { Screen } from "@/data/site"

type ScreenshotFigureProps = Readonly<{
  screen: Screen
  captionAlign?: "start" | "center"
  eager?: boolean
  marker?: "hero" | "proof"
  className?: string
}>

const MARKER = {
  hero: { "data-hero": true },
  proof: { "data-proof": true },
} as const

export function ScreenshotFigure({
  screen,
  captionAlign = "start",
  eager = false,
  marker,
  className,
}: ScreenshotFigureProps) {
  return (
    <figure className={cn("relative m-0", className)}>
      <div className="relative overflow-hidden border border-border bg-card p-1.5">
        <picture>
          <source srcSet={`./screens/${screen.file}.webp`} type="image/webp" />
          <img
            {...(marker ? MARKER[marker] : {})}
            src={`./screens/${screen.file}.png`}
            width={screen.width}
            height={screen.height}
            loading={eager ? "eager" : "lazy"}
            decoding="async"
            alt={screen.alt}
            className="block h-auto w-full"
          />
        </picture>
      </div>
      <figcaption
        className={cn(
          "mt-3 text-sm text-muted-foreground",
          captionAlign === "center" && "text-center"
        )}
      >
        {screen.caption}
      </figcaption>
    </figure>
  )
}
