import { ArrowRight } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { COPY, HERO_COMPOSITE, LICENSE_BADGE, PYPI_BADGE, PYPI_URL, RELEASE_BADGE, REPO_URL, RELEASES_URL } from "@/data/site"

import { DownloadStats } from "./download-stats"
import { ScreenshotFigure } from "./screenshot-figure"

export function Hero() {
  return (
    <section
      aria-labelledby="hero-title"
      className="relative overflow-hidden px-6 pt-24 pb-20 md:pt-32 md:pb-24"
    >
      <div className="relative mx-auto max-w-6xl">
        <div className="max-w-3xl">
          <Badge
            variant="outline"
            className="mb-5 h-auto gap-2 border-border bg-card px-3 py-1 font-mono text-[0.7rem] font-semibold tracking-[0.16em] text-accent-soft uppercase"
          >
            <span aria-hidden="true" className="size-1.5 bg-primary" />
            {COPY.hero.badge}
          </Badge>

          <h1
            id="hero-title"
            className="m-0 text-display leading-display font-extrabold tracking-display text-balance text-foreground"
          >
            {COPY.hero.title.map((line) => (
              <span key={line} className="block">
                {line}
              </span>
            ))}
          </h1>
          <p className="mt-6 max-w-2xl text-lead text-pretty text-muted-foreground">
            {COPY.hero.intro}
          </p>

          <div className="mt-8 flex flex-col items-start gap-2.5 sm:flex-row">
            <Button asChild size="lg">
              <a href="#install">Install</a>
            </Button>
            <Button asChild size="lg" variant="outline">
              <a href="#first-run">
                See first run
                <ArrowRight />
              </a>
            </Button>
          </div>

          <div className="mt-8 flex flex-wrap items-center gap-2">
            <a href={RELEASES_URL} aria-label="Release">
              <img
                src={RELEASE_BADGE}
                alt="Release"
                width={102}
                height={20}
                className="h-5 w-auto"
              />
            </a>
            <a href={PYPI_URL} aria-label="PyPI">
              <img
                src={PYPI_BADGE}
                alt="PyPI"
                width={86}
                height={20}
                className="h-5 w-auto"
              />
            </a>
            <a href={REPO_URL} aria-label="License">
              <img
                src={LICENSE_BADGE}
                alt="License"
                width={78}
                height={20}
                className="h-5 w-auto"
              />
            </a>
          </div>

          <DownloadStats />
        </div>
      </div>

      <div className="relative mx-auto mt-14 max-w-5xl md:ml-auto">
        <div
          aria-hidden="true"
          className="absolute -top-3 -left-3 size-12 bg-primary md:-top-5 md:-left-5 md:size-20"
        />
        <ScreenshotFigure
          screen={HERO_COMPOSITE}
          eager
          marker="hero"
          captionAlign="center"
          className="relative"
        />
      </div>
    </section>
  )
}
