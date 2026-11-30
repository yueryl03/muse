import { buttonVariants } from "@/components/ui/button";
import { cn } from "cn";

export function primaryClass(className?: string) {
  return cn(buttonVariants(), "h-10 rounded-sm px-4", className);
}

export function secondaryClass(className?: string) {
  return cn(
    buttonVariants({ variant: "outline" }),
    "h-10 rounded-sm border-line bg-elevated px-4",
    className,
  );
}

export function textClass(className?: string) {
  return cn(
    buttonVariants({ variant: "link" }),
    "h-10 rounded-sm px-0 text-bronze",
    className,
  );
}
