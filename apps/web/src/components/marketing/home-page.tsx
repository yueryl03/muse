import Link from "next/link";
import { ProductPreview } from "@/components/marketing/product-preview";
import { Reveal } from "@/components/marketing/reveal";
import { SiteHeader } from "@/components/marketing/site-header";
import { SampleStill } from "@/components/samples/sample-still";
import { primaryClass, secondaryClass } from "@/components/studio/buttons";

const stages = [
  ["01", "Brief analysis", "Read the product, the audience, and the commercial objective."],
  ["02", "Creative planning", "Propose a concept, a rationale, and a visual direction."],
  ["03", "Prompt construction", "Write a prompt for the model that will actually run."],
  ["04", "Model selection", "Choose from capability, budget, and expected latency."],
  ["05", "Human approval", "The plan waits until someone on the team accepts it."],
  ["06", "Media generation", "Images run in the worker. Video is submitted and polled."],
  ["07", "Multimodal evaluation", "A vision model scores the asset against the brief."],
  ["08", "Prompt refinement", "A weak score can revise the prompt, at most twice."],
  ["09", "Human review", "A person rates the work and picks what ships."],
  ["10", "Delivery", "The approved file stays with its prompt and its cost."],
] as const;

const capabilities = [
  ["Creative direction", "A planning step turns the brief into concept, palette, composition, and prompts the team can edit."],
  ["Image generation", "Seedream and FLUX.2 pro sit behind one image interface, including reference images where the model allows them."],
  ["Model comparison", "The same request can run on more than one model, with latency, cost, and a heuristic review beside the pictures."],
  ["Short video", "An approved still can become a Seedance clip. The job runs in the background."],
  ["Asset library", "Stills and video stay with the prompt, the model, and the campaign that produced them."],
  ["Recorded monitoring", "Success, latency, spend, and retries come from stored jobs. Sample figures stay labelled."],
] as const;

const examples = [
  { still: "atelier" as const, title: "Atelier No. 12", meta: "Seedream · 4:5" },
  { still: "hale" as const, title: "Hale stoneware", meta: "FLUX.2 pro · 1:1" },
  { still: "northline" as const, title: "Northline Field", meta: "Seedream · 16:9" },
];

export function HomePage() {
  return (
    <div className="bg-canvas text-ink">
      <SiteHeader />
      <main>
        <section className="mx-auto grid max-w-6xl items-end gap-12 px-4 pt-10 pb-16 md:px-8 md:pt-16 lg:grid-cols-2 lg:gap-16 lg:pb-24">
          <Reveal>
            <p className="text-xs tracking-[0.16em] text-bronze uppercase">
              Creative studio
            </p>
            <h1 className="mt-4 max-w-xl font-display text-[2.7rem] leading-[1.02] tracking-[-0.03em] text-ink sm:text-6xl lg:text-[4.4rem]">
              From creative brief to campaign-ready assets.
            </h1>
            <p className="mt-6 max-w-md text-base leading-7 text-ink-muted sm:text-lg">
              Muse keeps the brief, the direction, and the finished picture in
              one studio for agencies, shops, and brand teams.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link href="/studio" className={primaryClass()}>
                Open Studio
              </Link>
              <a href="#workflow" className={secondaryClass()}>
                See the workflow
              </a>
            </div>
          </Reveal>
          <Reveal>
            <ProductPreview />
          </Reveal>
        </section>

        <section className="border-t border-line">
          <div className="mx-auto max-w-6xl px-4 py-16 md:px-8 md:py-24">
            <Reveal>
              <p className="text-xs tracking-[0.16em] text-bronze uppercase">
                Sample studies
              </p>
              <h2 className="mt-3 max-w-lg font-display text-3xl tracking-tight sm:text-4xl">
                The work sits in the foreground.
              </h2>
            </Reveal>
            <div className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
              {examples.map((example) => (
                <Reveal key={example.title}>
                  <figure>
                    <div className="relative overflow-hidden border border-line">
                      <SampleStill
                        id={example.still}
                        className="aspect-[4/5] w-full"
                      />
                      <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] uppercase">
                        Sample
                      </span>
                    </div>
                    <figcaption className="mt-3 flex items-baseline justify-between text-sm">
                      <span>{example.title}</span>
                      <span className="text-ink-muted">{example.meta}</span>
                    </figcaption>
                  </figure>
                </Reveal>
              ))}
            </div>
            <Reveal className="mt-8 grid gap-6 border border-line bg-elevated md:grid-cols-[1.4fr_0.8fr]">
              <div className="relative">
                <SampleStill id="sunday" className="aspect-video w-full" />
                <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] uppercase">
                  Sample
                </span>
                <span className="absolute bottom-3 left-3 bg-ink px-2 py-1 text-[11px] tracking-[0.12em] text-canvas uppercase">
                  0:06 storyboard
                </span>
              </div>
              <div className="flex flex-col justify-end p-5">
                <p className="text-xs tracking-[0.16em] text-bronze uppercase">
                  Video study
                </p>
                <p className="mt-3 font-display text-2xl tracking-tight">
                  A still, then a short move.
                </p>
                <p className="mt-3 text-sm leading-6 text-ink-muted">
                  This frame is a sample storyboard. Seedance rendering is
                  connected in a later milestone.
                </p>
              </div>
            </Reveal>
          </div>
        </section>

        <section id="workflow" className="border-t border-line">
          <div className="mx-auto max-w-6xl px-4 py-16 md:px-8 md:py-24">
            <Reveal>
              <p className="text-xs tracking-[0.16em] text-bronze uppercase">
                Workflow
              </p>
              <h2 className="mt-3 max-w-xl font-display text-3xl tracking-tight sm:text-4xl">
                From the brief to a file someone approved.
              </h2>
            </Reveal>
            <ol className="mt-10 grid gap-x-12 sm:grid-cols-2">
              {stages.map(([number, title, text]) => (
                <li
                  key={number}
                  className="grid grid-cols-[3rem_1fr] gap-4 border-t border-line py-4"
                >
                  <span className="text-xs tracking-[0.14em] text-bronze">
                    {number}
                  </span>
                  <div>
                    <p className="text-sm text-ink">{title}</p>
                    <p className="mt-1 text-sm leading-6 text-ink-muted">{text}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="border-t border-line">
          <div className="mx-auto max-w-6xl px-4 py-16 md:px-8 md:py-24">
            <Reveal>
              <p className="text-xs tracking-[0.16em] text-bronze uppercase">
                Capabilities
              </p>
              <h2 className="mt-3 max-w-xl font-display text-3xl tracking-tight sm:text-4xl">
                A studio, with the models behind it.
              </h2>
              <p className="mt-4 max-w-xl text-sm leading-6 text-ink-muted">
                The studio you can open today runs on labelled sample material.
                Generation, comparison, and video are part of the product and
                connect in later milestones.
              </p>
            </Reveal>
            <div className="mt-10 grid gap-x-16 md:grid-cols-2">
              {capabilities.map(([title, text]) => (
                <div key={title} className="border-t border-line py-5">
                  <h3 className="text-base text-ink">{title}</h3>
                  <p className="mt-2 text-sm leading-6 text-ink-muted">{text}</p>
                </div>
              ))}
            </div>
            <div className="mt-12">
              <Link href="/studio" className={primaryClass()}>
                Open Studio
              </Link>
            </div>
          </div>
        </section>
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-8 text-sm text-ink-muted md:flex-row md:items-center md:justify-between md:px-8">
          <p className="font-display text-lg text-ink">Muse</p>
          <p>Demo mode. Sample assets, not live model output.</p>
        </div>
      </footer>
    </div>
  );
}
