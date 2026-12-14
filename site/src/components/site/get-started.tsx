import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { COPY, DOCS_URL } from "@/data/site"

import { Section } from "./section"

export function GetStarted() {
  return (
    <Section id="get-started" padded={false} className="max-w-5xl pb-20 md:pb-28">
      <Card className="relative overflow-hidden border-border bg-card px-6 py-12 text-center md:px-12">
        <div aria-hidden="true" className="absolute inset-x-0 top-0 h-0.5 bg-primary" />
        <CardContent>
          <h2 className="mb-3 text-headline leading-headline font-bold tracking-headline text-balance text-foreground">
            {COPY.cta.title}
          </h2>
          <p className="mx-auto mb-8 max-w-xl text-lg text-pretty text-muted-foreground">
            {COPY.cta.intro}
          </p>
          <div className="flex flex-col items-center justify-center gap-2.5 sm:flex-row">
            <Button asChild size="lg">
              <a href="#install">Install</a>
            </Button>
            <Button asChild size="lg" variant="outline">
              <a href={DOCS_URL}>Usage guide</a>
            </Button>
          </div>
        </CardContent>
      </Card>
    </Section>
  )
}
